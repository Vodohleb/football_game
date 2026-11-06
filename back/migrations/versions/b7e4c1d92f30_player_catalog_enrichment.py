"""player catalog enrichment and import jobs

Revision ID: b7e4c1d92f30
Revises: a1c2d3e4f5a6
Create Date: 2026-11-07 00:00:00.000000

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b7e4c1d92f30"
down_revision: str | None = "a1c2d3e4f5a6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "player_catalog", sa.Column("height_cm", sa.Integer(), nullable=True)
    )
    op.add_column(
        "player_catalog",
        sa.Column("preferred_foot", sa.String(length=16), nullable=True),
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "gender",
            sa.String(length=16),
            server_default="male",
            nullable=False,
        ),
    )
    op.add_column(
        "player_catalog",
        sa.Column("data_provider", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "data_status",
            sa.String(length=32),
            server_default="ACTIVE",
            nullable=False,
        ),
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "external_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "last_synced_at", sa.DateTime(timezone=True), nullable=True
        ),
    )
    op.add_column(
        "player_catalog",
        sa.Column(
            "attribute_version",
            sa.Integer(),
            server_default="1",
            nullable=False,
        ),
    )

    op.create_table(
        "player_attributes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("player_id", sa.Uuid(), nullable=False),
        sa.Column("attribute_version", sa.Integer(), nullable=False),
        sa.Column("overall_rating", sa.Integer(), nullable=False),
        sa.Column("pace", sa.Integer(), nullable=False),
        sa.Column("shooting", sa.Integer(), nullable=False),
        sa.Column("passing", sa.Integer(), nullable=False),
        sa.Column("dribbling", sa.Integer(), nullable=False),
        sa.Column("defending", sa.Integer(), nullable=False),
        sa.Column("physical", sa.Integer(), nullable=False),
        sa.Column("goalkeeper_diving", sa.Integer(), nullable=True),
        sa.Column("goalkeeper_handling", sa.Integer(), nullable=True),
        sa.Column("goalkeeper_kicking", sa.Integer(), nullable=True),
        sa.Column("goalkeeper_reflexes", sa.Integer(), nullable=True),
        sa.Column("goalkeeper_speed", sa.Integer(), nullable=True),
        sa.Column("goalkeeper_positioning", sa.Integer(), nullable=True),
        sa.Column(
            "calculation_source",
            sa.String(length=64),
            server_default="curated",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "overall_rating BETWEEN 1 AND 99",
            name=op.f("ck_player_attributes_overall_rating_range"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["player_catalog.id"],
            name=op.f("fk_player_attributes_player_id_player_catalog"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_player_attributes")),
        sa.UniqueConstraint(
            "player_id",
            "attribute_version",
            name="uq_player_attributes_version",
        ),
    )
    op.create_index(
        op.f("ix_player_attributes_player_id"),
        "player_attributes",
        ["player_id"],
        unique=False,
    )

    op.create_table(
        "data_import_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("import_type", sa.String(length=32), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column(
            "finished_at", sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column(
            "records_processed",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "records_created",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "records_updated",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "records_failed",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column("error_log", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_data_import_jobs")),
    )


def downgrade() -> None:
    op.drop_table("data_import_jobs")
    op.drop_index(
        op.f("ix_player_attributes_player_id"),
        table_name="player_attributes",
    )
    op.drop_table("player_attributes")
    op.drop_column("player_catalog", "attribute_version")
    op.drop_column("player_catalog", "last_synced_at")
    op.drop_column("player_catalog", "external_ids")
    op.drop_column("player_catalog", "data_status")
    op.drop_column("player_catalog", "data_provider")
    op.drop_column("player_catalog", "gender")
    op.drop_column("player_catalog", "preferred_foot")
    op.drop_column("player_catalog", "height_cm")
