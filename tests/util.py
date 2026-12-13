# Copyright (c) 2012-2024, Abilian SAS

"""The helpers of `abilian.testing.util`, and the fixture files the tiers share."""

from __future__ import annotations

from pathlib import Path

import pytest

from abilian.testing.util import (
    class_fqn,
    client_login,
    ensure_services_started,
    login,
    path_from_url,
    stop_all_services,
)

#: Fixture files shared by more than one test tier.
DATA_DIR = Path(__file__).parent / "data"

#: Where `make front` builds the pages' scripts; git does not keep them.
VITE_BUILD = (
    Path(__file__).parent.parent / "src" / "abilian" / "sbe" / "static" / "vite"
)


def require_vite_build() -> None:
    """Fail on the scripts not being built, rather than on what follows from it
    (a URL without its `?v=` stamp)."""
    if not (VITE_BUILD / "main.js").exists():
        pytest.fail("The pages' scripts are not built: run `make front` first.")


__all__ = (
    "DATA_DIR",
    "VITE_BUILD",
    "class_fqn",
    "client_login",
    "ensure_services_started",
    "login",
    "path_from_url",
    "require_vite_build",
    "stop_all_services",
)
