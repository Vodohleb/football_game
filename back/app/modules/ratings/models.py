import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import RatingReason
from app.core.database import Base

RATING_REASON_VALUES = ", ".join(
    f"'{reason.value}'" for reason in RatingReason
)


class Season(Base):
    __tablename__ = "seasons"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="dates_valid"),
        Index(
            "uq_seasons_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    ends_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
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


class UserRating(Base):
    __tablename__ = "user_ratings"
    __table_args__ = (
        CheckConstraint("rating >= 0", name="rating_non_negative"),
        CheckConstraint(
            "matches_played >= 0 AND wins >= 0 AND losses >= 0 AND draws >= 0",
            name="counters_non_negative",
        ),
        Index(
            "uq_user_ratings_user_global",
            "user_id",
            unique=True,
            postgresql_where=text("game_type_id IS NULL"),
        ),
        Index(
            "uq_user_ratings_user_game",
            "user_id",
            "game_type_id",
            unique=True,
            postgresql_where=text("game_type_id IS NOT NULL"),
        ),
        Index("ix_user_ratings_game_rating", "game_type_id", "rating"),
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
    game_type_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("game_types.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    rating: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1000, server_default="1000"
    )
    matches_played: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    wins: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    losses: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    draws: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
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


class RatingHistory(Base):
    __tablename__ = "rating_history"
    __table_args__ = (
        CheckConstraint(
            f"reason IN ({RATING_REASON_VALUES})", name="reason_valid"
        ),
        CheckConstraint("rating_before >= 0", name="before_non_negative"),
        CheckConstraint("rating_after >= 0", name="after_non_negative"),
        UniqueConstraint(
            "user_id", "idempotency_key", name="rating_history_user_idempotency"
        ),
        Index("ix_rating_history_created", "created_at"),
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
    game_type_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("game_types.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    season_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("seasons.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    rating_before: Mapped[int] = mapped_column(Integer, nullable=False)
    rating_after: Mapped[int] = mapped_column(Integer, nullable=False)
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    reference_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    idempotency_key: Mapped[str | None] = mapped_column(
        String(128), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
