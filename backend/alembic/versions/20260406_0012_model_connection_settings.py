from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260406_0012"
down_revision = "20260406_0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "system_settings",
        sa.Column("llm_api_base", sa.String(length=512), nullable=False, server_default=""),
    )
    op.add_column(
        "system_settings",
        sa.Column("llm_api_key", sa.Text(), nullable=True),
    )
    op.add_column(
        "system_settings",
        sa.Column("embedding_api_base", sa.String(length=512), nullable=False, server_default=""),
    )
    op.add_column(
        "system_settings",
        sa.Column("embedding_api_key", sa.Text(), nullable=True),
    )
    op.add_column(
        "system_settings",
        sa.Column("rerank_api_base", sa.String(length=512), nullable=False, server_default=""),
    )
    op.add_column(
        "system_settings",
        sa.Column("rerank_api_key", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("system_settings", "rerank_api_key")
    op.drop_column("system_settings", "rerank_api_base")
    op.drop_column("system_settings", "embedding_api_key")
    op.drop_column("system_settings", "embedding_api_base")
    op.drop_column("system_settings", "llm_api_key")
    op.drop_column("system_settings", "llm_api_base")
