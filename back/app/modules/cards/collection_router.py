from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CardRarity
from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.cards import service
from app.modules.users.models import User
from app.utils.pagination import PageParams, build_meta, pagination_params

router = APIRouter(prefix="/users/me/cards", tags=["collection"])


@router.get("")
async def list_my_cards(
    search: str | None = Query(default=None, max_length=64),
    position: str | None = Query(default=None, max_length=8),
    nationality: str | None = Query(default=None, max_length=64),
    club: str | None = Query(default=None, max_length=128),
    rarity: CardRarity | None = Query(default=None),
    min_rating: int | None = Query(default=None, ge=0, le=99),
    max_rating: int | None = Query(default=None, ge=0, le=99),
    sort: Literal[
        "rating_desc",
        "rating_asc",
        "name_asc",
        "acquired_desc",
        "rarity_asc",
        "rarity_desc",
        "position_asc",
    ] = Query(default="rating_desc"),
    page: PageParams = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cards, total = await service.list_collection(
        db,
        user_id=current_user.id,
        search=search,
        position=position,
        nationality=nationality,
        club=club,
        rarity=rarity,
        min_rating=min_rating,
        max_rating=max_rating,
        sort=sort,
        page=page,
    )
    items = [card.model_dump(mode="json") for card in cards]
    return success(items, build_meta(page.page, page.limit, total))


@router.get("/duplicates")
async def list_duplicates(
    page: PageParams = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    groups, total = await service.list_duplicates(
        db, user_id=current_user.id, page=page
    )
    items = [group.model_dump(mode="json") for group in groups]
    return success(items, build_meta(page.page, page.limit, total))


@router.get("/summary")
async def collection_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    summary = await service.get_collection_summary(
        db, user_id=current_user.id
    )
    return success(summary.model_dump(mode="json"))


@router.get("/{user_card_id}")
async def get_my_card(
    user_card_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    card = await service.get_collection_card(
        db, current_user.id, user_card_id
    )
    return success(card.model_dump(mode="json"))
