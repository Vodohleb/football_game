from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import FOOTBALL_POSITIONS, CardRarity
from app.core.exceptions import BadRequestError, NotFoundError
from app.modules.cards import repository as cards_repo
from app.modules.cards.schemas import CardRead
from app.modules.cards.service import build_card_read
from app.modules.players import repository as repo
from app.modules.players.models import PlayerCatalog
from app.modules.players.schemas import (
    PlayerAttributeRead,
    PlayerCareerRead,
    PlayerDetail,
    PlayerFactRead,
    PlayerRead,
)
from app.utils.pagination import PageParams


def _normalize_position(position: str | None) -> str | None:
    if not position:
        return None
    normalized = position.strip().upper()
    if normalized not in FOOTBALL_POSITIONS:
        raise BadRequestError(f"Unknown position: {position}")
    return normalized


def _validate_rating_range(min_rating: int | None, max_rating: int | None) -> None:
    if (
        min_rating is not None
        and max_rating is not None
        and min_rating > max_rating
    ):
        raise BadRequestError("min_rating must be less than or equal to max_rating")


async def list_players(
    db: AsyncSession,
    *,
    name: str | None,
    position: str | None,
    nationality: str | None,
    club: str | None,
    league: str | None,
    min_rating: int | None,
    max_rating: int | None,
    rarity: CardRarity | None,
    page: PageParams,
) -> tuple[list[PlayerCatalog], int]:
    _validate_rating_range(min_rating, max_rating)
    normalized_position = _normalize_position(position)

    return await repo.list_players(
        db,
        name=name.strip() if name else None,
        position=normalized_position,
        nationality=nationality,
        club=club,
        league=league,
        min_rating=min_rating,
        max_rating=max_rating,
        rarity=rarity.value if rarity else None,
        page=page,
    )


async def get_player_detail(db: AsyncSession, player_id: UUID) -> PlayerDetail:
    player = await repo.get_player(db, player_id)
    if player is None:
        raise NotFoundError("Player not found")

    career = await repo.list_career_entries(db, player_id)
    facts = await repo.list_facts(db, player_id)
    attributes = await repo.list_attributes(db, player_id)

    base = PlayerRead.model_validate(player)
    return PlayerDetail(
        **base.model_dump(),
        career=[PlayerCareerRead.model_validate(item) for item in career],
        facts=[PlayerFactRead.model_validate(item) for item in facts],
        attributes=[
            PlayerAttributeRead.model_validate(item) for item in attributes
        ],
    )


async def get_player_cards(db: AsyncSession, player_id: UUID) -> list[CardRead]:
    player = await repo.get_player(db, player_id)
    if player is None:
        raise NotFoundError("Player not found")

    cards = await cards_repo.list_active_cards_for_player(db, player_id)
    return [build_card_read(card, player) for card in cards]
