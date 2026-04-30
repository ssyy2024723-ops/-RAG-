"""Add document_types table and document_type_id to documents

Revision ID: 20260430_0014
Revises: 20260428_0013
Create Date: 2026-04-30

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260430_0014"
down_revision = "20260428_0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "document_types",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_document_types_name", "document_types", ["name"], unique=True)

    with op.batch_alter_table("documents") as batch_op:
        batch_op.add_column(sa.Column("document_type_id", sa.String(length=64), nullable=True))
        batch_op.create_index("ix_documents_document_type_id", ["document_type_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_documents_document_type_id",
            "document_types",
            ["document_type_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("documents") as batch_op:
        batch_op.drop_constraint("fk_documents_document_type_id", type_="foreignkey")
        batch_op.drop_index("ix_documents_document_type_id")
        batch_op.drop_column("document_type_id")

    op.drop_index("ix_document_types_name", table_name="document_types")
    op.drop_table("document_types")
