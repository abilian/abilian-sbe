# Copyright (c) 2012-2024, Abilian SAS

"""A few utility functions.

See https://docs.djangoproject.com/en/dev/topics/http/shortcuts/ for
more ideas of stuff to implement.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from flask import Response, current_app, make_response, url_for as flask_url_for
from flask.helpers import send_from_directory
from werkzeug.routing import BuildError

from abilian.core.application import as_application


def url_for(obj: Any, **kw: Any) -> str:
    """Polymorphic variant of Flask's `url_for` function.

    Behaves like the original function when the first argument is a
    string. When it's an object, it
    """
    if isinstance(obj, str):
        return flask_url_for(obj, **kw)

    try:
        return as_application(current_app).default_view.url_for(obj, **kw)
    except KeyError:
        if hasattr(obj, "_url"):
            return obj._url
        if hasattr(obj, "url"):
            return obj.url

    raise BuildError(repr(obj), kw, "GET")


def get_object_or_404(cls, *args):
    """Shorthand similar to Django's `get_object_or_404`."""

    return cls.query.filter(*args).first_or_404()


def send_file_from_directory(filename, directory, max_age=None):
    """Helper to add static rules, like in `abilian.app`.app.

    Example use::

       app.add_url_rule(
          app.static_url_path + '/abilian/<path:filename>',
          endpoint='abilian_static',
          view_func=partial(send_file_from_directory,
                            directory='/path/to/static/files/dir'))
    """
    response = send_from_directory(directory, filename, max_age=max_age)
    if max_age:
        # The URL carries the file's version, so this response can never go
        # stale: `immutable` tells the browser not to revalidate even on a
        # plain reload, which max-age alone does not prevent.
        response.cache_control.immutable = True

    return response


#: The types a browser is let show in the page itself: none of them runs a script.
#: Any other, HTML and SVG among them, is downloaded, lest an uploaded file run its
#: scripts as the site.
INLINE_CONTENT_TYPES = frozenset(
    {
        "text/plain",
        "application/pdf",
        "image/png",
        "image/jpeg",
        "image/gif",
        "image/webp",
    }
)


def content_response(
    content: bytes | str, content_type: str | None, filename: str, attach: bool = False
) -> Response:
    """`content` served as `content_type`: shown in the browser when the type is one
    of the `INLINE_CONTENT_TYPES`, downloaded as `filename` otherwise or when asked.
    """
    content_type = content_type or "application/octet-stream"
    response = make_response(content)
    response.headers["content-type"] = content_type
    # Else a browser may guess another type than the one sent, HTML among them.
    response.headers["X-Content-Type-Options"] = "nosniff"
    base_type = content_type.partition(";")[0].strip().lower()
    if attach or base_type not in INLINE_CONTENT_TYPES:
        # RFC 6266: the name in UTF-8, which every browser decodes.
        response.headers["content-disposition"] = (
            f"attachment; filename*=UTF-8''{quote(filename)}"
        )
    return response
