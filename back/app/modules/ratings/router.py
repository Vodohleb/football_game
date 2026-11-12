from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User
from app.services import leaderboard_service
from app.utils.pagination import PageParams, pagination_params

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("/global")
async def global_leaderboard(
    page: PageParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
):
    entries, meta = await leaderboard_service.get_global_leaderboard(db, page)
    return success(entries, meta)


@router.get("/game/{game_code}")
async def game_leaderboard(
    game_code: str,
    page: PageParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
):
    entries, meta = await leaderboard_service.get_game_leaderboard(
        db, game_code, page
    )
    return success(entries, meta)


@router.get("/game/{game_code}/daily")
async def daily_game_leaderboard(
    game_code: str,
    page: PageParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
):
    entries, meta = await leaderboard_service.get_daily_leaderboard(
        db, game_code, page
    )
    return success(entries, meta)


@router.get("/weekly")
async def weekly_leaderboard(
    page: PageParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
):
    entries, meta = await leaderboard_service.get_weekly_leaderboard(db, page)
    return success(entries, meta)


@router.get("/season")
async def season_leaderboard(
    page: PageParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
):
    entries, meta = await leaderboard_service.get_season_leaderboard(db, page)
    return success(entries, meta)


@router.get("/me")
async def my_leaderboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    data = await leaderboard_service.get_my_leaderboard(db, current_user.id)
    return success(data)
