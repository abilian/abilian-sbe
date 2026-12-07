# Copyright (c) 2026, Abilian SAS

"""A conversion tool that fails, or hangs, is a ConversionError saying why."""

from __future__ import annotations

import sys

import pytest

from abilian.services.conversion.exceptions import ConversionError
from abilian.services.conversion.handlers import run_tool


def test_a_failing_tool_says_what_it_said() -> None:
    cmd = [sys.executable, "-c", "import sys; sys.exit('no such page')"]

    with pytest.raises(ConversionError, match="no such page"):
        run_tool(cmd)


def test_a_hanging_tool_is_stopped() -> None:
    cmd = [sys.executable, "-c", "import time; time.sleep(10)"]

    with pytest.raises(ConversionError, match="timed out"):
        run_tool(cmd, timeout=1)


def test_a_missing_tool_is_a_conversion_error() -> None:
    with pytest.raises(ConversionError):
        run_tool(["no-such-conversion-tool"])
