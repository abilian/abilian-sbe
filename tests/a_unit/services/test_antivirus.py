# Copyright (c) 2026, Abilian SAS

"""The antivirus scans a file given by its path, as by its content."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, BinaryIO

import pytest

if TYPE_CHECKING:
    from pathlib import Path


# The module: the package names its service instance `service` too.
antivirus = importlib.import_module("abilian.services.antivirus.service")


class StubClamd:
    """ClamAV's client, answering that every stream is clean."""

    def __init__(self) -> None:
        self.scanned: list[bytes] = []

    def instream(self, stream: BinaryIO) -> dict[str, tuple[str, None]]:
        self.scanned.append(stream.read())
        stream.close()
        return {"stream": ("OK", None)}


def test_a_file_given_by_its_path_is_scanned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A path as `str` was encoded with a function for an encoding: TypeError."""
    clamd = StubClamd()
    monkeypatch.setattr(antivirus, "clamd", clamd)
    path = tmp_path / "report.txt"
    path.write_bytes(b"Nothing to see.")

    assert antivirus.AntiVirusService().scan(str(path)) is True
    assert clamd.scanned == [b"Nothing to see."]


@pytest.mark.parametrize(
    ("conf", "size"),
    [
        ("", antivirus.DEFAULT_STREAM_MAX_LENGTH),
        ("# StreamMaxLength 1M\n\nLogTime yes\n", antivirus.DEFAULT_STREAM_MAX_LENGTH),
        ("StreamMaxLength 26214400\n", 26214400),
        ("\nStreamMaxLength 100M\n", 100 * 1024**2),
        ("StreamMaxLength 1G\n", 1024**3),
        ("StreamMaxLength 512k\n", 512 * 1024),
    ],
)
def test_the_stream_limit_is_read_from_any_clamd_conf(conf: str, size: int) -> None:
    assert antivirus.stream_max_length(conf) == size


def test_an_answer_without_a_verdict_is_not_a_virus(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class Silent(StubClamd):
        def instream(self, stream: BinaryIO) -> dict:
            return {}

    monkeypatch.setattr(antivirus, "clamd", Silent())
    path = tmp_path / "report.txt"
    path.write_bytes(b"Nothing to see.")

    assert antivirus.AntiVirusService().scan(str(path)) is None
