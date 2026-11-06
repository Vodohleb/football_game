"""card position override and media settings

Revision ID: a1c2d3e4f5a6
Revises: 97faa094c9a9
Create Date: 2026-11-06 02:10:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a1c2d3e4f5a6"
down_revision: str | None = "97faa094c9a9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "player_cards",
        sa.Column("position", sa.String(length=8), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("player_cards", "position")
