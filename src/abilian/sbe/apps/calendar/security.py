# Copyright (c) 2026, Abilian SAS

"""Who may do what with the calendar's events."""

from __future__ import annotations

from typing import TYPE_CHECKING

from abilian.sbe.apps.communities.security import can_manage

if TYPE_CHECKING:
    from abilian.core.models.subjects import User

    from .models import Event


def can_write(user: User, event: Event) -> bool:
    """May `user` change or delete `event`? Who posted it, or the community's
    managers."""
    return event.creator == user or can_manage(user, event.community)
