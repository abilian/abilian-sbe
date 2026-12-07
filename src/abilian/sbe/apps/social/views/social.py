# Copyright (c) 2012-2024, Abilian SAS

"""The blueprint for this app."""

from __future__ import annotations

from typing import TYPE_CHECKING

from flask import redirect, url_for

from abilian.services.security import AUTHENTICATED
from abilian.web.access_blueprint import AccessControlBlueprint

if TYPE_CHECKING:
    from werkzeug.wrappers import Response


__all__ = ["social"]

MAX_LAST_USERS = 15
MAX_MESSAGES = 15

# The whole blueprint, not route by route: most routes here had no
# `@login_required`, and the user directory leaked to anonymous visitors.
social = AccessControlBlueprint(
    "social",
    __name__,
    url_prefix="/social",
    template_folder="../templates",
    allowed_roles=AUTHENTICATED,
)
route = social.route


@route("/")
def home() -> Response:
    """The feed moved to the site's home page, Mon fil."""
    return redirect(url_for("main.home"))
