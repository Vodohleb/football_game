import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

RARITY_VALUES = "'common', 'rare', 'special', 'world_class', 'icon', 'legend'"


class PlayerCard(Base):
    __tablename__ = "player_cards"
    __table_args__ = (
        CheckConstraint(f"rarity IN ({RARITY_VALUES})", name="rarity_valid"),
        CheckConstraint(
            "overall_rating BETWEEN 0 AND 99", name="overall_rating_range"
        ),
        CheckConstraint("pace BETWEEN 0 AND 99", name="pace_range"),
        CheckConstraint("shooting BETWEEN 0 AND 99", name="shooting_range"),
        CheckConstraint("passing BETWEEN 0 AND 99", name="passing_range"),
        CheckConstraint("dribbling BETWEEN 0 AND 99", name="dribbling_range"),
        CheckConstraint("defending BETWEEN 0 AND 99", name="defending_range"),
        CheckConstraint("physical BETWEEN 0 AND 99", name="physical_range"),
        Index("ix_player_cards_rarity_overall", "rarity", "overall_rating"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    player_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("player_catalog.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    card_name: Mapped[str] = mapped_column(String(128), nullable=False)
    special_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    position: Mapped[str | None] = mapped_column(String(8), nullable=True)
    rarity: Mapped[str] = mapped_column(String(32), nullable=False)
    overall_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    pace: Mapped[int] = mapped_column(Integer, nullable=False)
    shooting: Mapped[int] = mapped_column(Integer, nullable=False)
    passing: Mapped[int] = mapped_column(Integer, nullable=False)
    dribbling: Mapped[int] = mapped_column(Integer, nullable=False)
    defending: Mapped[int] = mapped_column(Integer, nullable=False)
    physical: Mapped[int] = mapped_column(Integer, nullable=False)
    card_design: Mapped[str | None] = mapped_column(String(32), nullable=True)
    season: Mapped[str | None] = mapped_column(String(16), nullable=True)
    card_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    release_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Historical snapshot of the card's identity. These fields are copied when
    # the card is issued so a later transfer or rename never mutates old cards.
    club_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("clubs.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    league_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leagues.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    nationality_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("countries.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    club_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    club_short_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    club_logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    league_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    league_short_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    league_logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    nationality_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    nationality_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    flag_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true", index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class UserCard(Base):
    __tablename__ = "user_cards"
    __table_args__ = (
        Index("ix_user_cards_user_card", "user_id", "card_id"),
        Index("ix_user_cards_user_active", "user_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    card_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("player_cards.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    acquired_from: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unknown", server_default="unknown"
    )
    acquired_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true", index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
