from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import QuestStatus
from app.modules.quests.models import Quest, UserQuest
from app.utils.pagination import PageParams


async def list_active_quests(
    db: AsyncSession, period: str
) -> list[Quest]:
    result = await db.execute(
        select(Quest)
        .where(Quest.period == period, Quest.is_active.is_(True))
        .order_by(Quest.sort_order, Quest.code)
    )
    return list(result.scalars().all())


async def list_active_quests_by_event(
    db: AsyncSession, event_type: str
) -> list[Quest]:
    result = await db.execute(
        select(Quest)
        .where(Quest.event_type == event_type, Quest.is_active.is_(True))
        .order_by(Quest.sort_order, Quest.code)
    )
    return list(result.scalars().all())


async def get_existing_quest_ids(
    db: AsyncSession, user_id: UUID, period_key: str
) -> set[UUID]:
    result = await db.execute(
        select(UserQuest.quest_id).where(
            UserQuest.user_id == user_id,
            UserQuest.period_key == period_key,
        )
    )
    return set(result.scalars().all())


async def get_user_quest_for_update(
    db: AsyncSession,
    user_id: UUID,
    quest_id: UUID,
    period_key: str,
) -> UserQuest | None:
    result = await db.execute(
        select(UserQuest)
        .where(
            UserQuest.user_id == user_id,
            UserQuest.quest_id == quest_id,
            UserQuest.period_key == period_key,
        )
        .with_for_update()
    )
    return result.scalar_one_or_none()


async def list_user_quests_for_period(
    db: AsyncSession, user_id: UUID, period_key: str
) -> list[tuple[UserQuest, Quest]]:
    result = await db.execute(
        select(UserQuest, Quest)
        .join(Quest, UserQuest.quest_id == Quest.id)
        .where(
            UserQuest.user_id == user_id,
            UserQuest.period_key == period_key,
        )
        .order_by(Quest.sort_order, Quest.code)
    )
    return [(user_quest, quest) for user_quest, quest in result.all()]


async def get_user_quest_with_quest_for_update(
    db: AsyncSession, user_id: UUID, user_quest_id: UUID
) -> tuple[UserQuest, Quest] | None:
    result = await db.execute(
        select(UserQuest, Quest)
        .join(Quest, UserQuest.quest_id == Quest.id)
        .where(
            UserQuest.id == user_quest_id,
            UserQuest.user_id == user_id,
        )
        .with_for_update()
    )
    row = result.first()
    if row is None:
        return None
    return row[0], row[1]


async def list_history(
    db: AsyncSession, user_id: UUID, page: PageParams
) -> tuple[list[tuple[UserQuest, Quest]], int]:
    conditions = [
        UserQuest.user_id == user_id,
        UserQuest.status.in_(
            [QuestStatus.CLAIMED.value, QuestStatus.EXPIRED.value]
        ),
    ]
    total = int(
        await db.scalar(
            select(func.count())
            .select_from(UserQuest)
            .where(*conditions)
        )
        or 0
    )
    result = await db.execute(
        select(UserQuest, Quest)
        .join(Quest, UserQuest.quest_id == Quest.id)
        .where(*conditions)
        .order_by(UserQuest.updated_at.desc(), UserQuest.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    return [(user_quest, quest) for user_quest, quest in result.all()], total
