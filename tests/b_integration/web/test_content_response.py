# Copyright (c) 2026, Abilian SAS

"""Files people uploaded, served so that none runs as the site."""

from __future__ import annotations

from typing import TYPE_CHECKING

from abilian.web.util import content_response

if TYPE_CHECKING:
    from flask import Flask


def test_an_uploaded_page_is_downloaded_not_shown(app: Flask) -> None:
    with app.test_request_context():
        response = content_response(b"<script></script>", "text/html", "page.html")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Content-Disposition"].startswith("attachment")


def test_a_name_outside_ascii_is_given_in_utf8(app: Flask) -> None:
    with app.test_request_context():
        response = content_response(b"", "text/plain", "été.txt", attach=True)

    disposition = response.headers["Content-Disposition"]
    assert disposition == "attachment; filename*=UTF-8''%C3%A9t%C3%A9.txt"
