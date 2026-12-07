# Copyright (c) 2012-2024, Abilian SAS

"""Create a SQLAlchemy instance and configure it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
import sqlalchemy.event
import sqlalchemy.orm

from abilian.core.sqlalchemy import SQLAlchemy
from abilian.core.sqlalchemy.extension import Base

if TYPE_CHECKING:
    from sqlalchemy.engine import Connection
    from sqlalchemy.sql.schema import MetaData

__all__ = ("db",)

# The session behaves as in SQLAlchemy 2.0. Notably, an object no longer joins
# the session through a backref: adding a child to a parent's collection, or
# giving it a parent, does not save it; add it to the session.


db = SQLAlchemy(model_class=Base, session_options={"future": True})


@sa.event.listens_for(db.metadata, "before_create")
@sa.event.listens_for(db.metadata, "before_drop")
def _filter_metadata_for_connection(
    target: MetaData, connection: Connection, **kw: Any
) -> None:
    """Listener to control what indexes get created.

    Useful for skipping postgres-specific indexes on a sqlite for example.

    It's looking for info entry `engines` on an index
    (`Index(info=dict(engines=['postgresql']))`), an iterable of engine names.
    """
    engine = connection.engine.name
    default_engines = (engine,)
    tables = target if isinstance(target, sa.Table) else kw.get("tables", [])
    for table in tables:
        indexes = list(table.indexes)
        for idx in indexes:
            if engine not in idx.info.get("engines", default_engines):
                table.indexes.remove(idx)
