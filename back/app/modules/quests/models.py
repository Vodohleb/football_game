import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import (
    QuestEventType,
    QuestPeriod,
    QuestStatus,
)
from app.core.database import Base

PERIOD_VALUES = ", ".join(
    f"'{period.value}'" for period in QuestPeriod
)
EVENT_VALUES = ", ".join(
    f"'{event.value}'" for event in QuestEventType
)
STATUS_VALUES = ", ".join(
    f"'{status.value}'" for status in QuestStatus
)


class Quest(Base):
    __tablename__ = "quests"
    __table_args__ = (
        CheckConstraint(f"period IN ({PERIOD_VALUES})", name="period_valid"),
        CheckConstraint(
            f"event_type IN ({EVENT_VALUES})", name="event_type_valid"
        ),
        CheckConstraint("target_value > 0", name="target_positive"),
        CheckConstraint(
            "reward_coins >= 0 AND reward_xp >= 0",
            name="rewards_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_value: Mapped[int] = mapped_column(Integer, nullable=False)
    reward_coins: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    reward_xp: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    period: Mapped[str] = mapped_column(String(8), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true", index=True
    )
    sort_order: Mapped[int] = mapped_column(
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


class UserQuest(Base):
    __tablename__ = "user_quests"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({STATUS_VALUES})", name="status_valid"
        ),
        CheckConstraint("progress >= 0", name="progress_non_negative"),
        UniqueConstraint(
            "user_id",
            "quest_id",
            "period_key",
            name="user_quest_period_unique",
        ),
        Index(
            "ix_user_quests_user_status_period",
            "user_id",
            "status",
            "period_key",
        ),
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
    quest_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("quests.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    period_key: Mapped[str] = mapped_column(String(16), nullable=False)
    progress: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=QuestStatus.AVAILABLE.value,
        server_default=QuestStatus.AVAILABLE.value,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    claimed_at: Mapped[datetime | None] = mapped_column(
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
