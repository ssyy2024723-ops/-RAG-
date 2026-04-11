from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260405_0005"
down_revision = "20260405_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "kg_entities",
        sa.Column("aliases_json", sa.Text(), nullable=True),
    )
    op.add_column(
        "kg_entities",
        sa.Column("mention_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column(
        "kg_entities",
        sa.Column("chunk_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column(
        "kg_entities",
        sa.Column("chapter_coverage", sa.Float(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column(
        "kg_entities",
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )

    op.add_column(
        "kg_relations",
        sa.Column("evidence_text", sa.Text(), nullable=True),
    )
    op.add_column(
        "kg_relations",
        sa.Column("evidence_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )

    op.add_column(
        "system_settings",
        sa.Column("graph_node_limit", sa.Integer(), nullable=False, server_default=sa.text("12")),
    )
    op.add_column(
        "system_settings",
        sa.Column("graph_focus_depth", sa.Integer(), nullable=False, server_default=sa.text("1")),
    )


def downgrade() -> None:
    op.drop_column("system_settings", "graph_focus_depth")
    op.drop_column("system_settings", "graph_node_limit")
    op.drop_column("kg_relations", "evidence_count")
    op.drop_column("kg_relations", "evidence_text")
    op.drop_column("kg_entities", "is_primary")
    op.drop_column("kg_entities", "chapter_coverage")
    op.drop_column("kg_entities", "chunk_count")
    op.drop_column("kg_entities", "mention_count")
    op.drop_column("kg_entities", "aliases_json")
