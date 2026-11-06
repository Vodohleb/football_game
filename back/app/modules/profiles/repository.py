from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.profiles.models import Profile


async def get_profile(db: AsyncSession, user_id: UUID) -> Profile | None:
    result = await db.execute(select(Profile).where(Profile.user_id == user_id))
    return result.scalar_one_or_none()


async def get_profile_for_update(
    db: AsyncSession, user_id: UUID
) -> Profile | None:
    result = await db.execute(
        select(Profile).where(Profile.user_id == user_id).with_for_update()
    )
    return result.scalar_one_or_none()
