# Copyright (c) 2026, Abilian SAS

"""Who may do what with a document, beyond the folders' rights."""

from __future__ import annotations

from typing import TYPE_CHECKING

from abilian.sbe.apps.communities.security import is_member
from abilian.services.security import MANAGE

from .repository import content_repository

if TYPE_CHECKING:
    from abilian.core.models.subjects import User

    from .models import Document


def may_open(user: User, doc: Document) -> bool:
    """Whether `user` may open `doc`, as its page asks: a member of its community,
    who may read every folder it is in. Its comments ask the same."""
    return is_member(user, doc.community) and content_repository.has_access(user, doc)


def may_take_lock(user: User, doc: Document) -> bool:
    """Whether `user` may lock, or unlock, `doc`: anyone when it is free; when it
    is locked, whoever locked it, or one who manages it. No one else ends another's
    work, or takes it over."""
    lock = doc.lock
    return (
        lock is None
        or lock.is_owner(user)
        or content_repository.has_permission(user, MANAGE, doc)
    )
