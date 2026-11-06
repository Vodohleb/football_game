from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.achievements.models import Achievement, UserAchievement


async def list_active_achievements(
    db: AsyncSession,
) -> list[Achievement]:
    result = await db.execute(
        select(Achievement)
        .where(Achievement.is_active.is_(True))
        .order_by(Achievement.condition_value, Achievement.code)
    )
    return list(result.scalars().all())


async def get_unlocked_ids(
    db: AsyncSession, user_id: UUID
) -> set[UUID]:
    result = await db.execute(
        select(UserAchievement.achievement_id).where(
            UserAchievement.user_id == user_id
        )
    )
    return set(result.scalars().all())


async def list_user_achievements(
    db: AsyncSession, user_id: UUID
) -> list[tuple[UserAchievement, Achievement]]:
    result = await db.execute(
        select(UserAchievement, Achievement)
        .join(
            Achievement,
            UserAchievement.achievement_id == Achievement.id,
        )
        .where(UserAchievement.user_id == user_id)
        .order_by(
            UserAchievement.unlocked_at.desc(), Achievement.code
        )
    )
    return [
        (user_achievement, achievement)
        for user_achievement, achievement in result.all()
    ]
