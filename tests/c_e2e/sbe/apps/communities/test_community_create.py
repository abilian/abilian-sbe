# Copyright (c) 2012-2024, Abilian SAS

"""Creating a community makes you a manager of it -- as a membership.

It used to be a clause in a predicate: `is_manager` granted to
`community.creator`, and `can_manage` -- which is what the route guard
enforces -- did not. So a creator who was not also a site admin was offered the
manage actions and refused by the views behind them, and "who manages this
community" could not be read off the member list or revoked through it.

Recording it as a membership makes the grant ordinary data: visible in the
members table, revocable there, and answerable by the same question as
everyone else's.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

import sqlalchemy as sa
from flask import url_for

from abilian.core.models.subjects import User
from abilian.sbe.apps.communities.models import MANAGER, Community
from abilian.sbe.apps.communities.security import can_manage
from abilian.services import security_service
from abilian.services.security import ADMIN
from tests.util import client_login, ensure_services_started

if TYPE_CHECKING:
    from flask.testing import FlaskClient

    from abilian.app import Application
    from abilian.core.sqlalchemy import SQLAlchemy

FORM = {
    "name": "Brand New",
    "description": "A community made by a test",
    "type": "informative",
    "__action": "create",
}


def test_the_creator_becomes_a_manager_member(
    app: Application, db: SQLAlchemy, client: FlaskClient
) -> None:
    ensure_services_started(["security"])
    admin = User(email="admin@example.com", password="test", can_login=True)  # noqa: S106
    db.session.add(admin)
    db.session.flush()
    security_service.grant_role(admin, ADMIN)
    db.session.flush()

    with client_login(client, admin):
        response = client.post(url_for("communities.new"), data=FORM)

    assert response.status_code == 302
    community = Community.query.filter(Community.name == FORM["name"]).one()

    assert community.creator == admin
    assert community.get_role(admin) == MANAGER, (
        "the creator is not in the member list, so nothing but a special case "
        "in a predicate could have said they manage it"
    )
    assert can_manage(admin, community)


def test_the_manager_picked_runs_it_and_not_its_maker(
    app: Application, db: SQLAlchemy, client: FlaskClient
) -> None:
    ensure_services_started(["security"])
    admin = _site_admin(db)
    picked = User(email="picked@example.com", password=uuid4().hex, can_login=True)
    db.session.add(picked)
    db.session.flush()

    with client_login(client, admin):
        response = client.post(
            url_for("communities.new"), data={**FORM, "manager": picked.id}
        )

    assert response.status_code == 302
    community = Community.query.filter(Community.name == FORM["name"]).one()
    assert community.get_role(picked) == MANAGER
    assert community.get_role(admin) is None


def test_a_deactivated_account_is_not_made_its_manager(
    app: Application, db: SQLAlchemy, client: FlaskClient
) -> None:
    ensure_services_started(["security"])
    admin = _site_admin(db)
    gone = User(email="gone@example.com", password=uuid4().hex, can_login=False)
    db.session.add(gone)
    db.session.commit()

    with client_login(client, admin):
        response = client.post(
            url_for("communities.new"), data={**FORM, "manager": gone.id}
        )

    assert response.status_code == 400
    assert not Community.query.filter(Community.name == FORM["name"]).count()


def test_a_new_community_takes_part_with_discussions_and_documents(
    app: Application, db: SQLAlchemy, client: FlaskClient
) -> None:
    """What the form offers ticked before anything is typed."""
    ensure_services_started(["security"])
    admin = _site_admin(db)

    with client_login(client, admin):
        html = client.get(url_for("communities.new")).get_data(as_text=True)

    assert 'value="participative" checked' in html
    assert 'name="has_forum" value="y" checked' in html
    assert 'name="has_wiki" value="y" >' in html
    assert 'name="manager"' in html


def _site_admin(db: SQLAlchemy) -> User:
    admin = User(email="admin@example.com", password=uuid4().hex, can_login=True)
    db.session.add(admin)
    db.session.flush()
    security_service.grant_role(admin, ADMIN)
    db.session.flush()
    return admin


def test_a_new_community_cannot_take_an_existing_name(
    app: Application, db: SQLAlchemy, client: FlaskClient, community1: Community
) -> None:
    ensure_services_started(["security"])
    admin = User(email="admin@example.com", password=uuid4().hex, can_login=True)
    db.session.add(admin)
    db.session.flush()
    security_service.grant_role(admin, ADMIN)
    db.session.commit()

    with client_login(client, admin):
        client.post(
            url_for("communities.new"), data={**FORM, "name": community1.name.upper()}
        )

    same_name = Community.query.filter(
        sa.func.lower(Community.name) == community1.name.lower()
    )
    assert same_name.count() == 1
