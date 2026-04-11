from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260406_0007"
down_revision = "20260406_0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE system_settings
            SET chunk_size = 1200,
                chunk_overlap = 120
            WHERE chunk_size = 500
              AND chunk_overlap = 80
            """
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE system_settings
            SET chunk_size = 500,
                chunk_overlap = 80
            WHERE chunk_size = 1200
              AND chunk_overlap = 120
            """
        )
    )
