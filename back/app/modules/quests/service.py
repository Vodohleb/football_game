from datetime import UTC, datetime, time, timedelta
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import (
    QuestPeriod,
    QuestStatus,
    WalletTransactionType,
)
from app.core.exceptions import ConflictError, NotFoundError
from app.core.logging import get_logger
from app.modules.quests import repository as repo
from app.modules.quests.models import Quest, UserQuest
from app.modules.quests.schemas import ClaimData, QuestItem
from app.services import reward_service, wallet_service
from app.utils.pagination import PageParams, build_meta
from app.utils.time import utcnow

logger = get_logger(__name__)


def period_key(period: str, now: datetime) -> str:
    normalized = QuestPeriod(period)
    shifted = now - timedelta(hours=settings.quest_reset_hour_utc)
    if normalized is QuestPeriod.DAILY:
        return shifted.date().isoformat()
    iso = shifted.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def period_end(period: str, now: datetime) -> datetime:
    normalized = QuestPeriod(period)
    shifted = now - timedelta(hours=settings.quest_reset_hour_utc)
    hour = settings.quest_reset_hour_utc
    if normalized is QuestPeriod.DAILY:
        next_date = shifted.date() + timedelta(days=1)
    else:
        next_date = shifted.date() + timedelta(
            days=7 - shifted.weekday()
        )
    return datetime.combine(next_date, time(hour=hour), tzinfo=UTC)


async def ensure_assignments(
    db: AsyncSession,
    user_id: UUID,
    period: str,
    now: datetime | None = None,
) -> tuple[str, datetime]:
    current = now or utcnow()
    key = period_key(period, current)
    quests = await repo.list_active_quests(db, period)
    existing = await repo.get_existing_quest_ids(db, user_id, key)

    for quest in quests:
        if quest.id in existing:
            continue
        db.add(
            UserQuest(
                user_id=user_id,
                quest_id=quest.id,
                period_key=key,
                progress=0,
                status=QuestStatus.AVAILABLE.value,
            )
        )
    await db.flush()
    return key, period_end(period, current)


async def add_progress(
    db: AsyncSession,
    user_id: UUID,
    event_type: str,
    amount: int,
    now: datetime | None = None,
) -> None:
    if amount <= 0:
        return

    current = now or utcnow()
    quests = await repo.list_active_quests_by_event(db, event_type)

    for quest in quests:
        key = period_key(quest.period, current)
        user_quest = await repo.get_user_quest_for_update(
            db, user_id, quest.id, key
        )

        if user_quest is None:
            progress = min(amount, quest.target_value)
            completed = progress >= quest.target_value
            db.add(
                UserQuest(
                    user_id=user_id,
                    quest_id=quest.id,
                    period_key=key,
                    progress=progress,
                    status=(
                        QuestStatus.COMPLETED.value
                        if completed
                        else QuestStatus.IN_PROGRESS.value
                    ),
                    completed_at=current if completed else None,
                )
            )
            await db.flush()
            continue

        if user_quest.status not in (
            QuestStatus.AVAILABLE.value,
            QuestStatus.IN_PROGRESS.value,
        ):
            continue

        user_quest.progress = min(
            quest.target_value, user_quest.progress + amount
        )
        if user_quest.progress >= quest.target_value:
            user_quest.status = QuestStatus.COMPLETED.value
            user_quest.completed_at = current
        else:
            user_quest.status = QuestStatus.IN_PROGRESS.value


def _quest_item(user_quest: UserQuest, quest: Quest) -> QuestItem:
    return QuestItem(
        user_quest_id=user_quest.id,
        code=quest.code,
        title=quest.title,
        description=quest.description,
        event_type=quest.event_type,
        period=quest.period,
        target_value=quest.target_value,
        reward_coins=quest.reward_coins,
        reward_xp=quest.reward_xp,
        progress=user_quest.progress,
        status=user_quest.status,
        period_key=user_quest.period_key,
        assigned_at=user_quest.assigned_at,
        completed_at=user_quest.completed_at,
        claimed_at=user_quest.claimed_at,
    )


async def get_period_quests(
    db: AsyncSession,
    user_id: UUID,
    period: str,
    now: datetime | None = None,
) -> tuple[list[dict], dict]:
    current = now or utcnow()
    key, end = await ensure_assignments(
        db, user_id, period, current
    )
    await db.commit()

    rows = await repo.list_user_quests_for_period(db, user_id, key)
    items = [
        _quest_item(user_quest, quest).model_dump(mode="json")
        for user_quest, quest in rows
    ]
    meta = {
        "period_key": key,
        "period_end": end.isoformat(),
    }
    return items, meta


async def claim_quest(
    db: AsyncSession,
    user_id: UUID,
    user_quest_id: UUID,
    now: datetime | None = None,
) -> ClaimData:
    current = now or utcnow()
    row = await repo.get_user_quest_with_quest_for_update(
        db, user_id, user_quest_id
    )
    if row is None:
        raise NotFoundError("Quest not found")

    user_quest, quest = row

    if user_quest.status == QuestStatus.CLAIMED.value:
        raise ConflictError(
            "Quest reward has already been claimed",
            code="QUEST_ALREADY_CLAIMED",
        )

    expected_key = period_key(quest.period, current)
    if (
        user_quest.status == QuestStatus.EXPIRED.value
        or user_quest.period_key != expected_key
    ):
        if user_quest.status != QuestStatus.CLAIMED.value:
            user_quest.status = QuestStatus.EXPIRED.value
            await db.commit()
        raise ConflictError("Quest has expired", code="QUEST_EXPIRED")

    if (
        user_quest.status != QuestStatus.COMPLETED.value
        or user_quest.progress < quest.target_value
    ):
        raise ConflictError(
            "Quest is not completed", code="QUEST_NOT_COMPLETED"
        )

    user_quest.status = QuestStatus.CLAIMED.value
    user_quest.claimed_at = current

    idempotency_key = f"quest:{user_quest.id}"
    if quest.reward_coins > 0:
        await wallet_service.process_transaction(
            db,
            user_id=user_id,
            amount=quest.reward_coins,
            transaction_type=WalletTransactionType.DAILY_QUEST_REWARD,
            reference_id=user_quest.id,
            idempotency_key=idempotency_key,
            description=f"Quest reward: {quest.title}",
        )
    if quest.reward_xp > 0:
        await reward_service.grant_xp(
            db,
            user_id,
            quest.reward_xp,
            reference_id=user_quest.id,
            idempotency_key=idempotency_key,
            description=f"Quest reward: {quest.title}",
        )

    await db.commit()
    logger.info(
        "quest_claimed",
        user_id=str(user_id),
        user_quest_id=str(user_quest.id),
        coins=quest.reward_coins,
        xp=quest.reward_xp,
    )
    return ClaimData(
        user_quest_id=user_quest.id,
        status=user_quest.status,
        coins_earned=quest.reward_coins,
        xp_earned=quest.reward_xp,
    )


async def get_history(
    db: AsyncSession, user_id: UUID, page: PageParams
) -> tuple[list[dict], dict]:
    rows, total = await repo.list_history(db, user_id, page)
    items = [
        _quest_item(user_quest, quest).model_dump(mode="json")
        for user_quest, quest in rows
    ]
    return items, build_meta(page.page, page.limit, total)


async def expire_stale_user_quests(
    db: AsyncSession, now: datetime | None = None
) -> int:
    current = now or utcnow()
    daily_key = period_key(QuestPeriod.DAILY.value, current)
    weekly_key = period_key(QuestPeriod.WEEKLY.value, current)
    statuses = [
        QuestStatus.AVAILABLE.value,
        QuestStatus.IN_PROGRESS.value,
        QuestStatus.COMPLETED.value,
    ]

    daily = await db.execute(
        update(UserQuest)
        .where(
            UserQuest.status.in_(statuses),
            UserQuest.period_key != daily_key,
            UserQuest.quest_id.in_(
                select(Quest.id).where(
                    Quest.period == QuestPeriod.DAILY.value
                )
            ),
        )
        .values(status=QuestStatus.EXPIRED.value)
    )
    weekly = await db.execute(
        update(UserQuest)
        .where(
            UserQuest.status.in_(statuses),
            UserQuest.period_key != weekly_key,
            UserQuest.quest_id.in_(
                select(Quest.id).where(
                    Quest.period == QuestPeriod.WEEKLY.value
                )
            ),
        )
        .values(status=QuestStatus.EXPIRED.value)
    )
    await db.commit()
    return int(daily.rowcount or 0) + int(weekly.rowcount or 0)
