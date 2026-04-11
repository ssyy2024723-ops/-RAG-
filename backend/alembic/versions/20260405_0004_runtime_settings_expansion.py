from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260405_0004"
down_revision = "20260405_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "system_settings",
        sa.Column("retrieval_document_count", sa.Integer(), nullable=False, server_default=sa.text("10")),
    )
    op.add_column(
        "system_settings",
        sa.Column("top_k_chunks", sa.Integer(), nullable=False, server_default=sa.text("5")),
    )
    op.add_column(
        "system_settings",
        sa.Column("rerank_top_n", sa.Integer(), nullable=False, server_default=sa.text("20")),
    )
    op.add_column(
        "system_settings",
        sa.Column("chunk_size", sa.Integer(), nullable=False, server_default=sa.text("500")),
    )
    op.add_column(
        "system_settings",
        sa.Column("chunk_overlap", sa.Integer(), nullable=False, server_default=sa.text("80")),
    )
    op.add_column(
        "system_settings",
        sa.Column("chunk_unit", sa.String(length=32), nullable=False, server_default="characters"),
    )
    op.add_column(
        "system_settings",
        sa.Column("embedding_dimension", sa.String(length=32), nullable=False, server_default="auto"),
    )

    op.execute("UPDATE system_settings SET top_k_chunks = COALESCE(top_k, 5)")
    op.execute("UPDATE system_settings SET rerank_top_n = CASE WHEN top_k_chunks > 20 THEN top_k_chunks ELSE 20 END")


def downgrade() -> None:
    op.drop_column("system_settings", "embedding_dimension")
    op.drop_column("system_settings", "chunk_unit")
    op.drop_column("system_settings", "chunk_overlap")
    op.drop_column("system_settings", "chunk_size")
    op.drop_column("system_settings", "rerank_top_n")
    op.drop_column("system_settings", "top_k_chunks")
    op.drop_column("system_settings", "retrieval_document_count")
