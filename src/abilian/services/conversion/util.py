# Copyright (c) 2012-2024, Abilian SAS

from __future__ import annotations

import contextlib
import os
from contextlib import contextmanager
from tempfile import mkstemp
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

# SlapOS installs LibreOffice outside the PATH.
if os.environ.get("LIBREOFFICEPATH"):
    os.environ["PATH"] += ":" + os.environ["LIBREOFFICEPATH"]


def get_tmp_dir() -> Path:
    from . import converter

    return converter.tmp_dir


# Utils
@contextmanager
def make_temp_file(
    blob: bytes | None = None,
    prefix: str = "tmp",
    suffix: str = "",
    tmp_dir: Path | None = None,
) -> Iterator[str]:
    if tmp_dir is None:
        tmp_dir = get_tmp_dir()

    fd, filename = mkstemp(dir=str(tmp_dir), prefix=prefix, suffix=suffix)
    if blob is not None:
        io = os.fdopen(fd, "wb")
        io.write(blob)
        io.close()
    else:
        os.close(fd)

    # Removed when a conversion fails too: it holds a copy of the document.
    try:
        yield filename
    finally:
        with contextlib.suppress(OSError):
            os.remove(filename)
