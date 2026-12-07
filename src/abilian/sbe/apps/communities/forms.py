# Copyright (c) 2012-2024, Abilian SAS

from __future__ import annotations

import sqlalchemy as sa
from flask import request
from wtforms import BooleanField, StringField, TextAreaField
from wtforms.validators import ValidationError, data_required, optional

from abilian.i18n import _, _l
from abilian.web.forms import Form
from abilian.web.forms.fields import ChoiceField, FileField
from abilian.web.forms.validators import length, open_png_or_jpeg
from abilian.web.forms.widgets import BooleanWidget, ImageInput, TextArea

from .models import CLOSED, ON_REQUEST, OPEN, Community


def strip(s: str) -> str:
    if s is None:
        # FIXME: this should not happen, but currently it does
        return ""
    return s.strip()


class CommunityForm(Form):
    name = StringField(label=_l("Name"), validators=[data_required()])
    description = TextAreaField(
        label=_l("Description"),
        validators=[data_required(), length(max=500)],
        widget=TextArea(resizeable="vertical"),
    )

    image = FileField(
        label=_l("Image"),
        widget=ImageInput(width=65, height=65),
        validators=[optional()],
    )

    type = ChoiceField(
        label=_("Type"),
        validators=[data_required()],
        filters=(strip,),
        choices=[
            (_l("informative"), "informative"),
            (_l("participative"), "participative"),
        ],
    )

    visibility = ChoiceField(
        label=_l("Who joins"),
        validators=[data_required()],
        # Closed unless said otherwise: as every community was before.
        filters=(lambda value: value or CLOSED,),
        choices=[
            (CLOSED, _l("Closed")),
            (ON_REQUEST, _l("Open, on request")),
            (OPEN, _l("Open")),
        ],
    )

    has_documents = BooleanField(label=_l("Has documents"), widget=BooleanWidget())
    has_wiki = BooleanField(label=_l("Has a wiki"), widget=BooleanWidget())
    has_forum = BooleanField(label=_l("Has a forum"), widget=BooleanWidget())

    def validate_name(self, field: StringField) -> None:
        name = field.data = field.data.strip()

        # Empty, or the community's own name kept: nothing to check.
        if not name or name == field.object_data:
            return

        # A new community, or a new name: two of one name, whatever its case,
        # cannot be told apart.
        if Community.query.filter(
            sa.func.lower(Community.name) == name.lower()
        ).count():
            raise ValidationError(_("A community with this name already exists"))

    def validate_description(self, field: TextAreaField) -> None:
        field.data = field.data.strip()

    def validate_image(self, field) -> None:
        if not request.form.get("image"):
            return
        open_png_or_jpeg(field.data)
