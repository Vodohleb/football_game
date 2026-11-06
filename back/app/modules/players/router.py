from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import FOOTBALL_POSITIONS, CardRarity
from app.core.database import get_db
from app.core.responses import success
from app.modules.players import repository as repo
from app.modules.players import service
from app.modules.players.schemas import PlayerRead
from app.utils.pagination import PageParams, build_meta, pagination_params

router = APIRouter(prefix="/players", tags=["players"])


@router.get("")
async def list_players(
    name: str | None = Query(default=None, max_length=64),
    position: str | None = Query(default=None, max_length=8),
    nationality: str | None = Query(default=None, max_length=64),
    club: str | None = Query(default=None, max_length=128),
    league: str | None = Query(default=None, max_length=128),
    min_rating: int | None = Query(default=None, ge=0, le=99),
    max_rating: int | None = Query(default=None, ge=0, le=99),
    rarity: CardRarity | None = Query(default=None),
    page: PageParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
):
    players, total = await service.list_players(
        db,
        name=name,
        position=position,
        nationality=nationality,
        club=club,
        league=league,
        min_rating=min_rating,
        max_rating=max_rating,
        rarity=rarity,
        page=page,
    )
    items = [
        PlayerRead.model_validate(player).model_dump(mode="json")
        for player in players
    ]
    return success(items, build_meta(page.page, page.limit, total))


@router.get("/positions")
async def list_positions():
    return success(FOOTBALL_POSITIONS)


@router.get("/nationalities")
async def list_nationalities(db: AsyncSession = Depends(get_db)):
    return success(await repo.list_nationalities(db))


@router.get("/leagues")
async def list_leagues(db: AsyncSession = Depends(get_db)):
    return success(await repo.list_leagues(db))


@router.get("/clubs")
async def list_clubs(db: AsyncSession = Depends(get_db)):
    return success(await repo.list_clubs(db))


@router.get("/{player_id}")
async def get_player(
    player_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    player = await service.get_player_detail(db, player_id)
    return success(player.model_dump(mode="json"))


@router.get("/{player_id}/cards")
async def get_player_cards(
    player_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    cards = await service.get_player_cards(db, player_id)
    return success([card.model_dump(mode="json") for card in cards])


@router.get("/{player_id}/attributes")
async def get_player_attributes(
    player_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    player = await service.get_player_detail(db, player_id)
    return success(
        [item.model_dump(mode="json") for item in player.attributes]
    )


@router.get("/{player_id}/image")
async def get_player_image(
    player_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    player = await service.get_player_detail(db, player_id)
    return success(
        {
            "player_id": str(player.id),
            "photo_url": player.photo_url,
            "fallback": player.photo_url is None,
        }
    )
