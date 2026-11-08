import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.modules.cards.models import RARITY_VALUES


class Pack(Base):
    __tablename__ = "packs"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price_non_negative"),
        CheckConstraint("cards_count > 0", name="cards_count_positive"),
        CheckConstraint(
            "purchase_limit_period IS NULL OR "
            "purchase_limit_period IN ('daily', 'weekly', 'lifetime')",
            name="purchase_limit_period_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[int] = mapped_column(BigInteger, nullable=False)
    cards_count: Mapped[int] = mapped_column(Integer, nullable=False)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(
        String(32), nullable=False, default="standard", server_default="standard"
    )
    min_rarity: Mapped[str | None] = mapped_column(String(32), nullable=True)
    special_names: Mapped[list[str] | None] = mapped_column(
        JSONB, nullable=True
    )
    purchase_limit_per_user: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    purchase_limit_period: Mapped[str | None] = mapped_column(
        String(16), nullable=True
    )
    walkout_min_rarity: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )
    walkout_min_overall: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true", index=True
    )
    available_from: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    available_to: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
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

    probabilities: Mapped[list["PackRarityProbability"]] = relationship(
        back_populates="pack",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="PackRarityProbability.rarity",
    )


class PackRarityProbability(Base):
    __tablename__ = "pack_rarity_probabilities"
    __table_args__ = (
        CheckConstraint(f"rarity IN ({RARITY_VALUES})", name="rarity_valid"),
        CheckConstraint(
            "probability > 0 AND probability <= 100", name="probability_range"
        ),
        CheckConstraint(
            "min_rating IS NULL OR (min_rating BETWEEN 0 AND 99)",
            name="min_rating_range",
        ),
        CheckConstraint(
            "max_rating IS NULL OR (max_rating BETWEEN 0 AND 99)",
            name="max_rating_range",
        ),
        CheckConstraint(
            "min_rating IS NULL OR max_rating IS NULL OR min_rating <= max_rating",
            name="rating_range_valid",
        ),
        UniqueConstraint("pack_id", "rarity", name="pack_rarity_unique"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    pack_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("packs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    rarity: Mapped[str] = mapped_column(String(32), nullable=False)
    probability: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )
    guaranteed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    min_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    pack: Mapped[Pack] = relationship(back_populates="probabilities")


class PackOpening(Base):
    __tablename__ = "pack_openings"
    __table_args__ = (
        CheckConstraint("coins_spent >= 0", name="coins_spent_non_negative"),
        CheckConstraint("balance_after >= 0", name="balance_after_non_negative"),
        UniqueConstraint(
            "user_id", "idempotency_key", name="pack_openings_user_idempotency"
        ),
        Index("ix_pack_openings_user_created", "user_id", "created_at"),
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
    pack_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("packs.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    coins_spent: Mapped[int] = mapped_column(BigInteger, nullable=False)
    balance_after: Mapped[int] = mapped_column(BigInteger, nullable=False)
    cards_received: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    result_meta: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
