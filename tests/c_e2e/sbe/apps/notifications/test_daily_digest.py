# Copyright (c) 2026, Abilian SAS

"""The daily digest reaches each subscriber once, however often its task runs.

Dramatiq delivers a message again when the worker running it dies, and retries
a task that failed: both run the digest a second time on the same day.
"""

from __future__ import annotations

import time
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, cast

import pytest
import sqlalchemy as sa

from abilian.core.extensions import mail
from abilian.core.models.subjects import User
from abilian.sbe.apps.communities.models import MEMBER
from abilian.sbe.apps.notifications.tasks import social
from abilian.services import get_service
from abilian.services.activity import ActivityEntry

if TYPE_CHECKING:
    from abilian.app import Application
    from abilian.core.sqlalchemy import SQLAlchemy
    from abilian.sbe.apps.communities.models import Community
    from abilian.services.preferences.service import PreferenceService


@pytest.fixture
def subscribers(db: SQLAlchemy, community1: Community) -> list[User]:
    """Three members subscribed to the digest, of a community someone joined."""
    preferences = cast("PreferenceService", get_service("preferences"))
    users = [
        User(email=f"{name}@example.com", first_name=name, can_login=True)
        for name in ("ann", "bob", "cy")
    ]
    db.session.add_all(users)
    db.session.flush()
    for user in users:
        community1.set_membership(user, MEMBER)
        preferences.set_preferences(user, **{"sbe:notifications:daily": True})
    db.session.add(
        ActivityEntry(
            actor=users[0],
            verb="join",
            object_type=community1.entity_type,
            object=community1,
        )
    )
    db.session.commit()
    return users


DAY = date(2026, 12, 7)


def run_digest(app: Application, day: date = DAY) -> list[str | tuple[str, str]]:
    with app.test_request_context(), mail.record_messages() as outbox:
        social.send_daily_social_digest(day)
    return sorted(message.recipients[0] for message in outbox)


def test_a_second_run_on_the_same_day_mails_nobody(
    app: Application, subscribers: list[User]
) -> None:
    assert run_digest(app) == [user.email for user in subscribers]

    assert run_digest(app) == []


def test_the_next_day_mails_everyone_again(
    app: Application, subscribers: list[User]
) -> None:
    run_digest(app)

    assert run_digest(app, DAY + timedelta(days=1)) == [u.email for u in subscribers]


def test_the_day_is_the_hosts_not_utcs(monkeypatch: pytest.MonkeyPatch) -> None:
    """A run at 23:30 UTC is on the next day in Paris, where the host is."""
    monkeypatch.setenv("TZ", "Europe/Paris")
    time.tzset()
    try:
        day = social.local_day(datetime(2026, 12, 7, 23, 30, tzinfo=UTC))
    finally:
        monkeypatch.undo()
        time.tzset()

    assert day == date(2026, 12, 8)


def test_a_failed_query_neither_stops_the_run_nor_resends_on_retry(
    app: Application,
    db: SQLAlchemy,
    subscribers: list[User],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A query failing for one user leaves the others mailed exactly once, and
    the retry mails that user alone.

    Only PostgreSQL aborts the transaction on a failed query: there the run
    used to stop at the next user, and each retry mailed the first ones again.
    SQLite and MariaDB pass without the fix.
    """
    send_to = social.send_daily_social_digest_to

    def send_failing_for_bob(user: User) -> int:
        if user.first_name == "bob":
            db.session.execute(sa.text("SELECT * FROM no_such_table"))
        return send_to(user)

    monkeypatch.setattr(social, "send_daily_social_digest_to", send_failing_for_bob)
    with (
        app.test_request_context(),
        mail.record_messages() as outbox,
        pytest.raises(social.DigestNotSentError),
    ):
        social.send_daily_social_digest(DAY)
    monkeypatch.undo()

    assert sorted(m.recipients[0] for m in outbox) == [
        "ann@example.com",
        "cy@example.com",
    ]

    assert run_digest(app) == ["bob@example.com"]
    assert run_digest(app) == []
