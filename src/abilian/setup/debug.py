# Copyright (c) 2012-2024, Abilian SAS

from __future__ import annotations

from flask import Blueprint, Flask, abort


def setup_debug(app: Flask) -> None:
    """In development, /http_error/<code> shows the page of an HTTP error."""
    http_error_pages = Blueprint("http_error_pages", __name__)

    @http_error_pages.route("/<int:code>")
    def error_page(code) -> None:
        abort(code)

    app.register_blueprint(http_error_pages, url_prefix="/http_error")
