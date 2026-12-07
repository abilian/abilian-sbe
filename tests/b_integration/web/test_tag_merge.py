# Copyright (c) 2026, Abilian SAS

"""Merging tags leaves each entity tagged once with the target."""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa

from abilian.core.models.tag import Tag, entity_tag_tbl
from abilian.web.tags.admin import merge_entity_tags

if TYPE_CHECKING:
    from abilian.core.sqlalchemy import SQLAlchemy
    from abilian.sbe.apps.communities.models import Community


def test_an_entity_with_several_merged_tags_gets_the_target_once(
    db: SQLAlchemy, community1: Community, community2: Community
) -> None:
    a, b, target = (Tag(ns="default", label=label) for label in ("a", "b", "t"))
    db.session.add_all([a, b, target])
    db.session.flush()
    rows = [(a, community1), (b, community1), (a, community2), (target, community2)]
    db.session.execute(
        entity_tag_tbl.insert(),
        [{"tag_id": tag.id, "entity_id": entity.id} for tag, entity in rows],
    )

    merge_entity_tags(db.session, [a.id, b.id], target.id)

    left = db.session.execute(
        sa.select(entity_tag_tbl.c.tag_id, entity_tag_tbl.c.entity_id)
    ).all()
    assert sorted(left) == sorted(
        [(target.id, community1.id), (target.id, community2.id)]
    )
