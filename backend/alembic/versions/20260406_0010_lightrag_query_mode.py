from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260406_0010"
down_revision = "20260406_0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "system_settings",
        sa.Column("lightrag_query_mode", sa.String(length=32), nullable=False, server_default="hybrid"),
    )


def downgrade() -> None:
    op.drop_column("system_settings", "lightrag_query_mode")
