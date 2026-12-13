# Copyright (c) 2012-2024, Abilian SAS

"""The helpers of `abilian.testing.util`, and the fixture files the tiers share."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

import pytest

from abilian.core.models.subjects import User
from abilian.sbe.apps.communities.models import MEMBER
from abilian.testing.util import (
    class_fqn,
    client_login,
    ensure_services_started,
    login,
    path_from_url,
    stop_all_services,
)

if TYPE_CHECKING:
    from abilian.core.sqlalchemy import SQLAlchemy
    from abilian.sbe.apps.communities.models import Community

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


def add_member(
    db: SQLAlchemy, community: Community, role: str = MEMBER, email: str | None = None
) -> User:
    """A new account that can sign in, made `role` in `community`, committed: the
    test app rolls back what a request leaves uncommitted."""
    user = User(
        email=email or f"{uuid4().hex}@example.com",
        password=uuid4().hex,
        can_login=True,
    )
    db.session.add(user)
    db.session.flush()
    community.set_membership(user, role)
    db.session.commit()
    return user


__all__ = (
    "DATA_DIR",
    "VITE_BUILD",
    "add_member",
    "class_fqn",
    "client_login",
    "ensure_services_started",
    "login",
    "path_from_url",
    "require_vite_build",
    "stop_all_services",
)
