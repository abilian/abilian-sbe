"""The day each user's daily digest last went out.

A digest run claims a user, and commits the claim, before mailing them: a
second run on the same day skips them.

Revision ID: c3e5a7b9d1f2
Revises: b7c2d4e6f8a1
Create Date: 2026-12-05
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "c3e5a7b9d1f2"
down_revision = "b7c2d4e6f8a1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("user", sa.Column("last_daily_digest", sa.Date(), nullable=True))


def downgrade() -> None:
    # In batch: SQLite before 3.35 has no DROP COLUMN, so the table is rebuilt.
    with op.batch_alter_table("user") as batch:
        batch.drop_column("last_daily_digest")
