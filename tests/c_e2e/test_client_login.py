# Copyright (c) 2026, Abilian SAS

"""`client_login` shows a test only what the app committed.

The test and the requests share one session, and logging out commits: without a
rollback first, a view that forgot to commit would pass its test.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from abilian.core.models.subjects import Group
from abilian.testing.util import client_login

if TYPE_CHECKING:
    from flask.testing import FlaskClient

    from abilian.core.models.subjects import User
    from abilian.core.sqlalchemy import SQLAlchemy


def test_what_a_request_did_not_commit_is_not_saved_by_logging_out(
    client: FlaskClient, db: SQLAlchemy, user: User
) -> None:
    db.session.commit()

    with client_login(client, user):
        # Stands for a view that adds a row and forgets to commit.
        db.session.add(Group(name="never committed"))
        db.session.flush()

    assert Group.query.filter_by(name="never committed").count() == 0
