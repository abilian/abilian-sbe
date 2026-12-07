"""Community counts that cannot drift.

The member count is counted when a community is loaded: its column goes. The
document count is counted again from the folder tree on each change; this
counts it once for the counts that drifted.

Revision ID: e5a7c9d1f3b4
Revises: d4f6b8c0e2a3
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "e5a7c9d1f3b4"
down_revision = "d4f6b8c0e2a3"
branch_labels = None
depends_on = None

#: The documents under a folder, at any depth.
DOCUMENTS_UNDER = sa.text("""
    WITH RECURSIVE tree(id) AS (
        SELECT id FROM cmisobject WHERE id = :folder_id
        UNION ALL
        SELECT o.id FROM cmisobject o JOIN tree ON o._parent_id = tree.id
    )
    SELECT COUNT(*) FROM tree JOIN entity ON entity.id = tree.id
    WHERE entity.entity_type = 'abilian.sbe.apps.documents.models.Document'
""")


def upgrade() -> None:
    # In batch: SQLite before 3.35 has no DROP COLUMN, so the table is rebuilt.
    with op.batch_alter_table("community") as batch:
        batch.drop_column("membership_count")

    conn = op.get_bind()
    communities = conn.execute(sa.text("SELECT id, folder_id FROM community"))
    for community_id, folder_id in communities.all():
        count = conn.execute(DOCUMENTS_UNDER, {"folder_id": folder_id}).scalar_one()
        conn.execute(
            sa.text("UPDATE community SET document_count = :count WHERE id = :id"),
            {"count": count, "id": community_id},
        )


def downgrade() -> None:
    op.add_column(
        "community",
        sa.Column("membership_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.execute("""
        UPDATE community SET membership_count = (
            SELECT COUNT(*) FROM community_membership
            WHERE community_membership.community_id = community.id
        )
    """)
