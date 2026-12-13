# Copyright (c) 2026, Abilian SAS

"""What conversion leaves on disk: no temporary copy of a document, and a cache
pruned of what is old."""

from __future__ import annotations

import os
import time
from typing import TYPE_CHECKING

import pytest

from abilian.services.conversion.cache import Cache
from abilian.services.conversion.util import make_temp_file

if TYPE_CHECKING:
    from pathlib import Path


def test_a_failed_conversion_leaves_no_copy_of_the_document(tmp_path: Path) -> None:
    def convert() -> None:
        with make_temp_file(b"the document", tmp_dir=tmp_path):
            msg = "LibreOffice gave up"
            raise RuntimeError(msg)

    with pytest.raises(RuntimeError):
        convert()

    assert list(tmp_path.iterdir()) == []


def test_the_cache_forgets_what_is_old(tmp_path: Path) -> None:
    cache = Cache()
    cache.cache_dir = tmp_path
    cache.set(("pdf", "old"), b"%PDF old")
    cache.set(("txt", "new"), "new text")
    a_month_ago = time.time() - 31 * 24 * 3600
    os.utime(tmp_path / "pdf" / "old.blob", (a_month_ago, a_month_ago))

    cache.prune(30 * 24 * 3600)

    assert ("pdf", "old") not in cache
    assert cache.get(("txt", "new")) == "new text"
