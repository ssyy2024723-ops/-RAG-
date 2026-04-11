from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260403_0002"
down_revision = "20260403_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("system_settings", sa.Column("use_rerank", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("system_settings", sa.Column("include_sources", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column(
        "system_settings",
        sa.Column("retrieval_mode", sa.String(length=32), nullable=False, server_default="hybrid"),
    )
    op.add_column("processing_jobs", sa.Column("config_json", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("processing_jobs", "config_json")
    op.drop_column("system_settings", "retrieval_mode")
    op.drop_column("system_settings", "include_sources")
    op.drop_column("system_settings", "use_rerank")
