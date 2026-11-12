"""quiz player catalog fields

Revision ID: e5a9c1d3b7f2
Revises: d4c1a7b9e2f0
Create Date: 2026-11-12 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e5a9c1d3b7f2"
down_revision: str | None = "d4c1a7b9e2f0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "player_catalog", sa.Column("first_name", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "player_catalog", sa.Column("last_name", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "alternative_names",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "player_catalog", sa.Column("career_start_year", sa.Integer(), nullable=True)
    )
    op.add_column(
        "player_catalog", sa.Column("career_end_year", sa.Integer(), nullable=True)
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "is_retired",
            sa.Boolean(),
            server_default="false",
            nullable=False,
        ),
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "popularity_level",
            sa.Integer(),
            server_default="3",
            nullable=False,
        ),
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "achievements",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "quiz_enabled",
            sa.Boolean(),
            server_default="false",
            nullable=False,
        ),
    )
    op.add_column(
        "player_catalog",
        sa.Column("photo_source", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "player_career_entries",
        sa.Column("country", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "player_career_entries",
        sa.Column("position", sa.String(length=8), nullable=True),
    )

    op.create_check_constraint(
        "popularity_level_range",
        "player_catalog",
        "popularity_level BETWEEN 1 AND 5",
    )
    op.create_index(
        "ix_player_catalog_quiz_enabled",
        "player_catalog",
        ["quiz_enabled"],
        unique=False,
    )

    # Preserve already curated rows as quiz-eligible. The dedicated quiz seed
    # enables legends and retired players that never had an EA card.
    op.execute(
        "UPDATE player_catalog SET quiz_enabled = true "
        "WHERE data_provider = 'curated'"
    )
    op.execute(
        "UPDATE player_catalog SET "
        "last_name = NULLIF(regexp_replace(full_name, '^.*\\s', ''), full_name), "
        "first_name = NULLIF(regexp_replace(full_name, '\\s+\\S+$', ''), full_name)"
    )


def downgrade() -> None:
    op.drop_index(
        "ix_player_catalog_quiz_enabled", table_name="player_catalog"
    )
    op.drop_constraint(
        "popularity_level_range", "player_catalog", type_="check"
    )
    op.drop_column("player_career_entries", "position")
    op.drop_column("player_career_entries", "country")
    op.drop_column("player_catalog", "photo_source")
    op.drop_column("player_catalog", "quiz_enabled")
    op.drop_column("player_catalog", "achievements")
    op.drop_column("player_catalog", "popularity_level")
    op.drop_column("player_catalog", "is_retired")
    op.drop_column("player_catalog", "career_end_year")
    op.drop_column("player_catalog", "career_start_year")
    op.drop_column("player_catalog", "alternative_names")
    op.drop_column("player_catalog", "last_name")
    op.drop_column("player_catalog", "first_name")
