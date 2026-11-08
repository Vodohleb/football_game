"""card identity snapshots and countries/clubs/leagues

Revision ID: c2b2f0a1d4e5
Revises: b7e4c1d92f30
Create Date: 2026-11-07 21:30:00.000000

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "c2b2f0a1d4e5"
down_revision: str | None = "b7e4c1d92f30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "countries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("code", sa.String(length=8), nullable=True),
        sa.Column("flag_url", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_countries")),
    )
    op.create_index(
        op.f("ix_countries_name"), "countries", ["name"], unique=True
    )
    op.create_index(
        op.f("ix_countries_code"), "countries", ["code"], unique=True
    )

    op.create_table(
        "clubs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("short_name", sa.String(length=64), nullable=True),
        sa.Column("country_id", sa.Uuid(), nullable=True),
        sa.Column("logo_url", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["country_id"],
            ["countries.id"],
            name=op.f("fk_clubs_country_id_countries"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_clubs")),
    )
    op.create_index(op.f("ix_clubs_name"), "clubs", ["name"], unique=True)
    op.create_index(
        op.f("ix_clubs_country_id"), "clubs", ["country_id"], unique=False
    )

    op.create_table(
        "leagues",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("short_name", sa.String(length=64), nullable=True),
        sa.Column("country_id", sa.Uuid(), nullable=True),
        sa.Column("logo_url", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["country_id"],
            ["countries.id"],
            name=op.f("fk_leagues_country_id_countries"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leagues")),
    )
    op.create_index(
        op.f("ix_leagues_name"), "leagues", ["name"], unique=True
    )
    op.create_index(
        op.f("ix_leagues_country_id"),
        "leagues",
        ["country_id"],
        unique=False,
    )

    op.add_column(
        "player_cards",
        sa.Column(
            "card_version",
            sa.Integer(),
            server_default="1",
            nullable=False,
        ),
    )
    op.add_column(
        "player_cards", sa.Column("release_date", sa.Date(), nullable=True)
    )
    op.add_column(
        "player_cards", sa.Column("special_name", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "player_cards", sa.Column("club_id", sa.Uuid(), nullable=True)
    )
    op.add_column(
        "player_cards", sa.Column("league_id", sa.Uuid(), nullable=True)
    )
    op.add_column(
        "player_cards", sa.Column("nationality_id", sa.Uuid(), nullable=True)
    )
    op.add_column(
        "player_cards", sa.Column("club_name", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "player_cards",
        sa.Column("club_short_name", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "player_cards", sa.Column("club_logo_url", sa.Text(), nullable=True)
    )
    op.add_column(
        "player_cards", sa.Column("league_name", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "player_cards",
        sa.Column("league_short_name", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "player_cards", sa.Column("league_logo_url", sa.Text(), nullable=True)
    )
    op.add_column(
        "player_cards",
        sa.Column("nationality_name", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "player_cards",
        sa.Column("nationality_code", sa.String(length=8), nullable=True),
    )
    op.add_column(
        "player_cards", sa.Column("flag_url", sa.Text(), nullable=True)
    )
    op.add_column(
        "player_cards", sa.Column("photo_url", sa.Text(), nullable=True)
    )

    op.create_foreign_key(
        op.f("fk_player_cards_club_id_clubs"),
        "player_cards",
        "clubs",
        ["club_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        op.f("fk_player_cards_league_id_leagues"),
        "player_cards",
        "leagues",
        ["league_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        op.f("fk_player_cards_nationality_id_countries"),
        "player_cards",
        "countries",
        ["nationality_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_player_cards_club_id"), "player_cards", ["club_id"], unique=False
    )
    op.create_index(
        op.f("ix_player_cards_league_id"),
        "player_cards",
        ["league_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_player_cards_nationality_id"),
        "player_cards",
        ["nationality_id"],
        unique=False,
    )

    # Historical snapshot for rows issued before this migration. Reference
    # ids are filled by `python -m scripts.seed_ea_players`.
    op.execute(
        """
        UPDATE player_cards AS c
        SET club_name = COALESCE(c.club_name, p.current_club),
            league_name = COALESCE(c.league_name, p.league),
            nationality_name = COALESCE(c.nationality_name, p.nationality),
            photo_url = COALESCE(c.photo_url, p.photo_url),
            release_date = COALESCE(c.release_date, c.created_at::date),
            card_version = COALESCE(c.card_version, 1)
        FROM player_catalog AS p
        WHERE c.player_id = p.id
        """
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_player_cards_nationality_id"), table_name="player_cards"
    )
    op.drop_index(
        op.f("ix_player_cards_league_id"), table_name="player_cards"
    )
    op.drop_index(op.f("ix_player_cards_club_id"), table_name="player_cards")
    op.drop_constraint(
        op.f("fk_player_cards_nationality_id_countries"),
        "player_cards",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_player_cards_league_id_leagues"),
        "player_cards",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_player_cards_club_id_clubs"),
        "player_cards",
        type_="foreignkey",
    )
    for column in (
        "photo_url",
        "flag_url",
        "nationality_code",
        "nationality_name",
        "league_logo_url",
        "league_short_name",
        "league_name",
        "club_logo_url",
        "club_short_name",
        "club_name",
        "nationality_id",
        "league_id",
        "club_id",
        "special_name",
        "release_date",
        "card_version",
    ):
        op.drop_column("player_cards", column)

    op.drop_index(op.f("ix_leagues_country_id"), table_name="leagues")
    op.drop_index(op.f("ix_leagues_name"), table_name="leagues")
    op.drop_table("leagues")
    op.drop_index(op.f("ix_clubs_country_id"), table_name="clubs")
    op.drop_index(op.f("ix_clubs_name"), table_name="clubs")
    op.drop_table("clubs")
    op.drop_index(op.f("ix_countries_code"), table_name="countries")
    op.drop_index(op.f("ix_countries_name"), table_name="countries")
    op.drop_table("countries")
