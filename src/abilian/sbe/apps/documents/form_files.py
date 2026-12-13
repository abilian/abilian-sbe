# Copyright (c) 2026, Abilian SAS

"""The files of a wiki page or an event, attached and removed from its form when it
is saved: new ones in the `attachments` field, those to remove ticked as
`remove_attachment` (`ads_macros.files_field`).

A browser cannot fill a file field again: when the form is sent back, the files it
sent are kept as uploads, and listed ticked as `kept_upload` until it is saved."""

from __future__ import annotations

from typing import TYPE_CHECKING

from flask import current_app, request

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from typing import Any

    from werkzeug.datastructures import FileStorage

    from abilian.core.models.subjects import User

    from .models import BaseContent

#: The files a form sent back keeps, each named by its upload handle.
KEPT_UPLOAD = "kept_upload"


def attach_files(
    attachments: list, files: Iterable[FileStorage], make: Callable[..., BaseContent]
) -> int:
    """Add `files` to `attachments`, each made by `make`; how many there were. A
    file field left empty sends a file with no name, which is not one."""
    named = [f for f in files if f.filename]
    for f in named:
        attachment = make(name=f.filename)
        attachment.set_content(f.read(), f.content_type)
        attachments.append(attachment)
    return len(named)


def attach_uploads(
    user: User,
    handles: Iterable[str],
    attachments: list,
    make: Callable[..., BaseContent],
) -> None:
    """Add to `attachments`, each made by `make`, the files `user` sent ahead that
    `handles` name. A handle that names none of theirs is skipped."""
    for upload in current_app.extensions["uploads"].describe(user, handles):
        attachment = make(name=upload["filename"])
        attachment.set_content(upload["path"].read_bytes(), upload["mimetype"])
        attachments.append(attachment)


def kept_uploads(user: User) -> list[dict[str, Any]]:
    """The files of a form sent back, to list again: those it sent, stored as
    uploads of `user`, and those it kept from before. None for a form not sent."""
    if request.method != "POST":
        return []
    uploads = current_app.extensions["uploads"]
    sent = [
        uploads.add_file(user, f, filename=f.filename, mimetype=f.content_type)
        for f in request.files.getlist("attachments")
        if f.filename
    ]
    return uploads.describe(user, [*request.form.getlist(KEPT_UPLOAD), *sent])


def apply_form_files(
    user: User, attachments: list, make: Callable[..., BaseContent]
) -> None:
    """What the form asked of the files: new ones attached, kept ones too, and
    those ticked taken off, among `attachments` only, whatever ids were posted."""
    attach_files(attachments, request.files.getlist("attachments"), make)
    attach_uploads(user, request.form.getlist(KEPT_UPLOAD), attachments, make)
    removed = set(request.form.getlist("remove_attachment", type=int))
    for attachment in [a for a in attachments if a.id in removed]:
        attachments.remove(attachment)


def form_touches_files() -> bool:
    """Whether the form attached or removed any file."""
    attached = any(f.filename for f in request.files.getlist("attachments"))
    return attached or any(
        request.form.getlist(name) for name in (KEPT_UPLOAD, "remove_attachment")
    )
