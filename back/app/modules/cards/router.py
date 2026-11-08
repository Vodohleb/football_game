from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CardRarity
from app.core.database import get_db
from app.core.responses import success
from app.modules.cards import service
from app.utils.pagination import PageParams, build_meta, pagination_params

router = APIRouter(prefix="/cards", tags=["cards"])


@router.get("")
async def list_cards(
    search: str | None = Query(default=None, max_length=64),
    position: str | None = Query(default=None, max_length=8),
    nationality: str | None = Query(default=None, max_length=64),
    club: str | None = Query(default=None, max_length=128),
    league: str | None = Query(default=None, max_length=128),
    rarity: CardRarity | None = Query(default=None),
    min_rating: int | None = Query(default=None, ge=0, le=99),
    max_rating: int | None = Query(default=None, ge=0, le=99),
    sort: Literal[
        "rating_desc",
        "rating_asc",
        "name_asc",
        "rarity_asc",
        "rarity_desc",
        "position_asc",
    ] = Query(default="rating_desc"),
    page: PageParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
):
    cards, total = await service.list_cards(
        db,
        search=search,
        position=position,
        nationality=nationality,
        club=club,
        league=league,
        rarity=rarity,
        min_rating=min_rating,
        max_rating=max_rating,
        sort=sort,
        page=page,
    )
    items = [card.model_dump(mode="json") for card in cards]
    return success(items, build_meta(page.page, page.limit, total))


@router.get("/compare")
async def compare_cards(
    card_a: UUID = Query(...),
    card_b: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    comparison = await service.compare_cards(db, card_a, card_b)
    return success(comparison.model_dump(mode="json"))


@router.get("/{card_id}")
async def get_card(
    card_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    card = await service.get_card(db, card_id)
    return success(card.model_dump(mode="json"))
