# Copyright (c) 2012-2024, Abilian SAS

from __future__ import annotations

import sys
from itertools import count
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

import jinja2
import sqlalchemy as sa
import sqlalchemy.orm
import svcs
from flask import Flask, appcontext_pushed, g, request_started
from flask_super import register_commands
from flask_talisman import DEFAULT_CSP_POLICY, Talisman
from loguru import logger

from abilian.core import extensions, signals

# Vite integration now handled by Flask-Vite in setup/extensions.py
from abilian.services import settings_service
from abilian.services.security import ANONYMOUS
from abilian.services.settings.models import Setting
from abilian.web.access_blueprint import allow_access_for_roles
from abilian.web.nav import setup_nav_and_breadcrumbs

from .blueprints import setup_blueprints
from .debug import setup_debug
from .extensions import init_extensions, init_sentry
from .logging import init_logging

if TYPE_CHECKING:
    from collections.abc import Mapping

    from abilian.app import Application


def setup_app(app: Application, plugins=None) -> None:
    # At this point we have loaded all external config files:
    # SQLALCHEMY_DATABASE_URI is definitively fixed (it cannot be defined in
    # database AFAICT), and LOGGING_FILE cannot be set in DB settings.

    svcs.flask.init_app(app)

    init_logging(app)
    init_sentry(app)

    # time to load config bits from database: 'settings'
    # First init required stuff: db to make queries, and settings service
    extensions.db.init_app(app)
    settings_service.init_app(app)
    load_stored_settings(app)
    if not app.debug and not app.testing:
        check_required_settings(app.config)

    init_extensions(app)

    app.register_jinja_loaders(jinja2.PackageLoader("abilian.web"))

    app.install_default_handlers()

    if app.debug and not app.testing:
        setup_debug(app)

    if not app.debug:
        # CSP
        Talisman(
            app,
            content_security_policy=content_security_policy(app.config),
            force_https=app.config.get("TALISMAN_FORCE_HTTPS", True),
        )

    setup_blueprints(app)

    plugins = (plugins or []) + list(app.config["PLUGINS"])

    with app.app_context():
        app.plugin_manager.register_plugins(plugins)

    init_access_controllers(app)

    # Vite assets don't need finalization like Flask-Assets did

    # At this point all models should have been imported: time to configure
    # mappers. Normally Sqlalchemy does it when needed but mappers may be
    # configured inside sa.orm.class_mapper() which hides a
    # misconfiguration: if a mapper is misconfigured its exception is
    # swallowed by class_mapper(model) results in this laconic
    # (and misleading) message: "model is not mapped"
    sa.orm.configure_mappers()

    if not app.testing:
        with app.app_context():
            # Time to generate the JS API
            signals.register_js_api.send(app)

            # Initialize Abilian core services.
            # Must come after all entity classes have been declared.
            # Delegated to ServiceManager. Will need some configuration love
            # later.
            app.service_manager.start_services()

    connect_signals()

    # Register CLI commands
    register_commands(app)


def load_stored_settings(app: Flask) -> None:
    """The settings saved from the administration, over those of the configuration
    files: each process reads them as it starts."""
    with app.app_context():
        try:
            # No table yet: the database is still to be made (`flask initdb`).
            if not sa.inspect(extensions.db.engine).has_table(Setting.__tablename__):
                return
            stored = settings_service.namespace("config").as_dict()
        except sa.exc.OperationalError as e:
            # The process starts all the same, on its files' settings, and says so.
            logger.error(
                "Settings saved from the administration not read, the database "
                "does not answer: {error}",
                error=e,
            )
            return
    app.config.update(stored)


#: What a site cannot run without, and has no default: the address mails come
#: from, and the host name their links are built on.
REQUIRED_SETTINGS = ("MAIL_SENDER", "SERVER_NAME")


def check_required_settings(config: Mapping[str, Any]) -> None:
    """Stop at startup on a required setting left unset: unchecked, the site
    started, then failed each mail it sent."""
    missing = [key for key in REQUIRED_SETTINGS if not config.get(key)]
    if missing:
        names = ", ".join(f"FLASK_{key}" for key in missing)
        # A message makes the exit status 1: a supervisor sees a failure.
        sys.exit(f"Required settings are not set: {names}")


def connect_signals() -> None:
    request_started.connect(setup_nav_and_breadcrumbs)


def content_security_policy(config: Mapping[str, Any]) -> dict[str, str]:
    """The configured policy, letting the browser report to Sentry if it does.

    `default-src 'self'` also covers `connect-src`, so the reports the Sentry
    SDK sends to the DSN's host would be refused.
    """
    policy = dict(config.get("CONTENT_SECURITY_POLICY", DEFAULT_CSP_POLICY))
    dsn = config.get("SENTRY_DSN")
    if dsn and config.get("SENTRY_SDK_URL"):
        url = urlsplit(dsn)
        origin = f"{url.scheme}://{url.netloc.rpartition('@')[2]}"
        policy["connect-src"] = f"{policy.get('connect-src', "'self'")} {origin}"
    return policy


def init_access_controllers(app: Application) -> None:
    app.add_access_controller(
        "static", allow_access_for_roles(ANONYMOUS), endpoint=True
    )
    # For the platform that checks the app is up, which does not sign in.
    app.add_access_controller(
        "health.health", allow_access_for_roles(ANONYMOUS), endpoint=True
    )
