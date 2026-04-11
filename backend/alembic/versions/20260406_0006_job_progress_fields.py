from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260406_0006"
down_revision = "20260405_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "processing_jobs",
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column(
        "processing_jobs",
        sa.Column("progress_message", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("processing_jobs", "progress_message")
    op.drop_column("processing_jobs", "progress_percent")
