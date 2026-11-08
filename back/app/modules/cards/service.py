from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import FOOTBALL_POSITIONS, CardRarity
from app.core.exceptions import BadRequestError, NotFoundError
from app.modules.cards import repository as repo
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.cards.schemas import (
    CardComparison,
    CardDetail,
    CardPlayer,
    CardRead,
    CardStatComparison,
    CollectionSummary,
    DuplicateGroup,
    UserCardInstance,
    UserCardRead,
)
from app.modules.players.models import PlayerCatalog
from app.utils.pagination import PageParams

SortOption = Literal[
    "rating_desc",
    "rating_asc",
    "name_asc",
    "rarity_asc",
    "rarity_desc",
    "position_asc",
]
CollectionSortOption = Literal[
    "rating_desc",
    "rating_asc",
    "name_asc",
    "acquired_desc",
    "rarity_asc",
    "rarity_desc",
    "position_asc",
]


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


def build_card_read(card: PlayerCard, player: PlayerCatalog) -> CardRead:
    """Build the public card contract.

    Card rows keep a historical snapshot of club/league/nationality. Older
    rows created before that snapshot existed fall back to the player catalog.
    """

    return CardRead(
        id=card.id,
        player_id=card.player_id,
        player_name=player.short_name,
        player_full_name=player.full_name,
        nationality=card.nationality_name or player.nationality,
        position=card.position or player.primary_position,
        club=card.club_name or player.current_club,
        league=card.league_name or player.league,
        card_name=card.card_name,
        rarity=card.rarity,
        overall_rating=card.overall_rating,
        pace=card.pace,
        shooting=card.shooting,
        passing=card.passing,
        dribbling=card.dribbling,
        defending=card.defending,
        physical=card.physical,
        card_design=card.card_design,
        season=card.season,
        is_active=card.is_active,
        created_at=card.created_at,
        photo_url=card.photo_url or player.photo_url,
        special_name=card.special_name,
        card_version=card.card_version,
        release_date=card.release_date,
        nationality_code=card.nationality_code,
        flag_url=card.flag_url,
        club_short_name=card.club_short_name,
        league_short_name=card.league_short_name,
        club_logo_url=card.club_logo_url,
        league_logo_url=card.league_logo_url,
    )


def build_card_detail(card: PlayerCard, player: PlayerCatalog) -> CardDetail:
    base = build_card_read(card, player)
    player_data = CardPlayer.model_validate(player)
    return CardDetail(
        **base.model_dump(),
        player=player_data.model_copy(
            update={"card_position": card.position}
        ),
    )


async def list_cards(
    db: AsyncSession,
    *,
    search: str | None,
    position: str | None,
    nationality: str | None,
    club: str | None,
    league: str | None,
    rarity: CardRarity | None,
    min_rating: int | None,
    max_rating: int | None,
    sort: SortOption,
    page: PageParams,
) -> tuple[list[CardRead], int]:
    _validate_rating_range(min_rating, max_rating)
    normalized_position = _normalize_position(position)

    rows, total = await repo.list_cards(
        db,
        search=search.strip() if search else None,
        position=normalized_position,
        nationality=nationality,
        club=club,
        league=league,
        rarity=rarity.value if rarity else None,
        min_rating=min_rating,
        max_rating=max_rating,
        sort=sort,
        page=page,
    )
    return [build_card_read(card, player) for card, player in rows], total


async def get_card(db: AsyncSession, card_id: UUID) -> CardDetail:
    row = await repo.get_card_with_player(db, card_id)
    if row is None:
        raise NotFoundError("Card not found")
    card, player = row
    return build_card_detail(card, player)


STAT_COMPARISON_LABELS: tuple[tuple[str, str], ...] = (
    ("pace", "PAC"),
    ("shooting", "SHO"),
    ("passing", "PAS"),
    ("dribbling", "DRI"),
    ("defending", "DEF"),
    ("physical", "PHY"),
    ("overall_rating", "OVR"),
)


async def compare_cards(
    db: AsyncSession, card_a_id: UUID, card_b_id: UUID
) -> CardComparison:
    row_a = await repo.get_card_with_player(db, card_a_id)
    row_b = await repo.get_card_with_player(db, card_b_id)
    if row_a is None or row_b is None:
        raise NotFoundError("Card not found")

    card_a = build_card_read(*row_a)
    card_b = build_card_read(*row_b)
    deltas = [
        CardStatComparison(
            stat=stat,
            label=label,
            card_a=int(getattr(card_a, stat)),
            card_b=int(getattr(card_b, stat)),
            delta=int(getattr(card_a, stat)) - int(getattr(card_b, stat)),
        )
        for stat, label in STAT_COMPARISON_LABELS
    ]
    return CardComparison(
        card_a=card_a,
        card_b=card_b,
        overall_delta=card_a.overall_rating - card_b.overall_rating,
        stat_deltas=deltas,
    )


def build_user_card_read(
    user_card: UserCard, card: PlayerCard, player: PlayerCatalog
) -> UserCardRead:
    return UserCardRead(
        id=user_card.id,
        card_id=user_card.card_id,
        acquired_from=user_card.acquired_from,
        acquired_at=user_card.acquired_at,
        is_active=user_card.is_active,
        card=build_card_read(card, player),
    )


async def list_collection(
    db: AsyncSession,
    *,
    user_id: UUID,
    search: str | None,
    position: str | None,
    nationality: str | None,
    club: str | None,
    rarity: CardRarity | None,
    min_rating: int | None,
    max_rating: int | None,
    sort: CollectionSortOption,
    page: PageParams,
) -> tuple[list[UserCardRead], int]:
    _validate_rating_range(min_rating, max_rating)
    normalized_position = _normalize_position(position)

    rows, total = await repo.list_user_cards(
        db,
        user_id=user_id,
        search=search.strip() if search else None,
        position=normalized_position,
        nationality=nationality,
        club=club,
        rarity=rarity.value if rarity else None,
        min_rating=min_rating,
        max_rating=max_rating,
        sort=sort,
        page=page,
    )
    return [
        build_user_card_read(user_card, card, player)
        for user_card, card, player in rows
    ], total


async def get_collection_summary(
    db: AsyncSession, *, user_id: UUID
) -> CollectionSummary:
    (
        total_cards,
        unique_cards,
        best_rating,
        average_rating,
        by_rarity,
        best_row,
    ) = await repo.get_collection_summary(db, user_id=user_id)

    best_card = (
        build_user_card_read(best_row[0], best_row[1], best_row[2])
        if best_row is not None
        else None
    )

    return CollectionSummary(
        total_cards=total_cards,
        unique_cards=unique_cards,
        duplicate_cards=max(0, total_cards - unique_cards),
        best_rating=best_rating,
        average_rating=round(average_rating, 1) if average_rating is not None else None,
        by_rarity=by_rarity,
        best_card=best_card,
    )


async def get_collection_card(
    db: AsyncSession, user_id: UUID, user_card_id: UUID
) -> UserCardRead:
    row = await repo.get_user_card(db, user_id, user_card_id)
    if row is None:
        raise NotFoundError("Card not found")
    user_card, card, player = row
    return build_user_card_read(user_card, card, player)


async def list_duplicates(
    db: AsyncSession, *, user_id: UUID, page: PageParams
) -> tuple[list[DuplicateGroup], int]:
    rows, total = await repo.list_duplicate_groups(db, user_id=user_id, page=page)
    groups = [
        DuplicateGroup(
            card=build_card_read(card, player),
            count=count,
            instances=[
                UserCardInstance.model_validate(instance)
                for instance in instances
            ],
        )
        for card, player, instances, count in rows
    ]
    return groups, total
