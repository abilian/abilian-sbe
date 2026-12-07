# Copyright (c) 2012-2024, Abilian SAS

"""Elements to build test cases for an :class:`abilian.app.Application`"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

import sqlalchemy as sa
from flask_login import login_user, logout_user
from hyperlink import URL
from sqlalchemy import text
from sqlalchemy.engine import make_url

from abilian.core.extensions import db
from abilian.services import get_service
from abilian.web import url_for

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

    from flask.testing import FlaskClient

    from abilian.app import Application
    from abilian.core.models.subjects import User
    from abilian.core.sqlalchemy import SQLAlchemy

__all__ = (
    "check_test_database",
    "class_fqn",
    "cleanup_db",
    "client_login",
    "ensure_services_started",
    "login",
    "path_from_url",
    "stop_all_services",
)


def path_from_url(url) -> str:
    url = str(url)
    return f"/{'/'.join(URL.from_text(url).path)}"


def client_login(client: FlaskClient, user: User) -> AbstractContextManager:
    """Log `user` in, and out at the end of the block.

    The test and the requests share one session. What a request changed and
    did not commit is rolled back before logging out, whose own commit would
    otherwise save it: a test then sees only what the app really committed.
    """
    data = {"email": user.email, "password": user._password}
    response = client.post(url_for("login.login_post"), data=data)
    assert response.status_code == 302
    # assert current_user.is_authenticated
    # assert current_user.id == user.id

    class LoginContext:
        def __enter__(self):
            return None

        def __exit__(self, type, value, traceback):
            db.session.rollback()
            response = client.post(url_for("login.logout"))
            assert response.status_code == 302
            # assert current_user.is_anonymous

    return LoginContext()


def login(user, remember=False, force=False):
    """Perform user login for `user`, so that code needing a logged-in user can
    work.

    This method can also be used as a context manager, so that logout is
    performed automatically::

        with login(user):
            assert ...

    .. seealso:: :meth:`logout`
    """
    # self._login_tests_sanity_check()
    success = login_user(user, remember=remember, force=force)
    if not success:
        msg = "User is not active, cannot login; or use force=True"
        raise ValueError(msg)

    class LoginContext:
        def __enter__(self):
            return None

        def __exit__(self, type, value, traceback):
            logout_user()

    return LoginContext()


#: The suffix that marks a database as one the tests may wipe out.
TEST_DATABASE_SUFFIX = "_test"


class NotATestDatabaseError(Exception):
    """The tests were pointed at a database they must not wipe out."""


def check_test_database(uri: str) -> None:
    """Refuse a database the tests could not wipe out without harm.

    The tests drop every table between two tests, and the URI comes from the
    environment: one left over from a shell that runs the site would empty its
    database. Allowed: SQLite in memory or in a temporary directory, and any
    database whose name ends with `_test`.
    """
    url = make_url(uri)
    name = url.database or ""
    if url.get_backend_name() == "sqlite":
        if name in ("", ":memory:"):
            return
        path = Path(name).resolve()
        if path.stem.endswith(TEST_DATABASE_SUFFIX):
            return
        if path.is_relative_to(Path(tempfile.gettempdir()).resolve()):
            return
    elif name.endswith(TEST_DATABASE_SUFFIX):
        return

    msg = (
        f"Refusing to run the tests on {url.render_as_string()}: they drop every"
        f" table. Use SQLite in memory or in a temporary directory, or a"
        f" database whose name ends with {TEST_DATABASE_SUFFIX!r}."
    )
    raise NotATestDatabaseError(msg)


def cleanup_db(db: SQLAlchemy) -> None:
    """Drop all the tables, in a way that doesn't raise integrity errors."""
    check_test_database(str(db.engine.url))
    if db.engine.name in ("mysql", "mariadb"):
        _delete_tables(db)
        db.session.remove()
        return

    # The rows can form a cycle -- a community's root folder, a wiki page of
    # that community, an attachment of that page -- which no table order can
    # delete. So the tables are dropped, not emptied: PostgreSQL drops the
    # constraints first, and SQLite, which checks them on DROP TABLE, does it
    # with its foreign keys off.
    #
    # The session goes first: drop_all() runs on its own connection and, on
    # PostgreSQL, would wait forever for the locks of an open transaction.
    db.session.remove()
    is_sqlite = db.engine.name == "sqlite"
    with db.engine.connect() as connection:
        # Not in a transaction, where SQLite ignores this pragma.
        if is_sqlite:
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        db.metadata.drop_all(connection)
        connection.commit()
        if is_sqlite:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")


def _delete_tables(db: SQLAlchemy) -> None:
    """Empty every table, on MySQL and MariaDB."""
    db.session.execute(text("SET FOREIGN_KEY_CHECKS=0;"))
    # Those there are: before the first test, the tables may not be made yet.
    existing = set(sa.inspect(db.session.connection()).get_table_names())
    for table in reversed(db.metadata.sorted_tables):
        if table.name in existing:
            db.session.execute(table.delete())
    rows = db.session.execute(
        text(
            "SELECT TABLE_NAME FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = DATABASE() AND AUTO_INCREMENT > 1;"
        )
    ).fetchall()
    for (tbl_name,) in rows:
        db.session.execute(text(f"ALTER TABLE `{tbl_name}` AUTO_INCREMENT = 1;"))
    db.session.execute(text("SET FOREIGN_KEY_CHECKS=1;"))
    db.session.commit()


def ensure_services_started(services: list[str]) -> None:
    for service_name in services:
        service = get_service(service_name)
        if not service.running:
            service.start()


def stop_all_services(app: Application) -> None:
    for service in app.service_manager.list_services():
        if service.running:
            service.stop()


def class_fqn(cls: type) -> str:
    return f"{cls.__module__}.{cls.__qualname__}"
