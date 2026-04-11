from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260406_0008"
down_revision = "20260406_0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "system_settings",
        sa.Column("processing_timeout_seconds", sa.Integer(), nullable=False, server_default=sa.text("600")),
    )


def downgrade() -> None:
    op.drop_column("system_settings", "processing_timeout_seconds")
