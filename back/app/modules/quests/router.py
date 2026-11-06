from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.quests import service
from app.modules.users.models import User
from app.utils.pagination import PageParams, pagination_params

router = APIRouter(prefix="/quests", tags=["quests"])


@router.get("/daily")
async def daily_quests(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, meta = await service.get_period_quests(
        db, current_user.id, "daily"
    )
    return success(items, meta)


@router.get("/weekly")
async def weekly_quests(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, meta = await service.get_period_quests(
        db, current_user.id, "weekly"
    )
    return success(items, meta)


@router.get("/history")
async def quest_history(
    page: PageParams = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, meta = await service.get_history(db, current_user.id, page)
    return success(items, meta)


@router.post("/{user_quest_id}/claim")
async def claim_quest(
    user_quest_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    claim = await service.claim_quest(
        db, current_user.id, user_quest_id
    )
    return success(claim.model_dump(mode="json"))
