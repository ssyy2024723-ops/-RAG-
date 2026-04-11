from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260406_0011"
down_revision = "20260406_0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "system_settings",
        sa.Column("lightrag_llm_max_async", sa.Integer(), nullable=False, server_default=sa.text("8")),
    )
    op.add_column(
        "system_settings",
        sa.Column("lightrag_embedding_batch_num", sa.Integer(), nullable=False, server_default=sa.text("64")),
    )
    op.add_column(
        "system_settings",
        sa.Column("embedding_batch_size", sa.Integer(), nullable=False, server_default=sa.text("64")),
    )


def downgrade() -> None:
    op.drop_column("system_settings", "embedding_batch_size")
    op.drop_column("system_settings", "lightrag_embedding_batch_num")
    op.drop_column("system_settings", "lightrag_llm_max_async")
