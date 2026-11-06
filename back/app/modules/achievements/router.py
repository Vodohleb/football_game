from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.achievements import service
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User

achievements_router = APIRouter(
    prefix="/achievements", tags=["achievements"]
)
user_achievements_router = APIRouter(
    prefix="/users", tags=["achievements"]
)


@achievements_router.get("")
async def list_achievements(db: AsyncSession = Depends(get_db)):
    achievements = await service.list_achievements(db)
    return success(
        [achievement.model_dump(mode="json") for achievement in achievements]
    )


@user_achievements_router.get("/me/achievements")
async def my_achievements(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    achievements = await service.get_my_achievements(
        db, current_user.id
    )
    return success(achievements)


@user_achievements_router.get("/me/achievements/progress")
async def my_achievement_progress(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    progress = await service.get_my_achievement_progress(
        db, current_user.id
    )
    return success(progress)


@user_achievements_router.get("/{user_id}/achievements")
async def user_achievements(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    achievements = await service.get_user_achievements(db, user_id)
    return success(achievements)
