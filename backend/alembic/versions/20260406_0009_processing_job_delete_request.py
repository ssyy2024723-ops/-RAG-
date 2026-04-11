from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260406_0009"
down_revision = "20260406_0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "processing_jobs",
        sa.Column("delete_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("processing_jobs", "delete_requested")
