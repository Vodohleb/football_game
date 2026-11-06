from collections import defaultdict
from uuid import UUID

from sqlalchemy import case, distinct, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.modules.cards.models import PlayerCard, UserCard
from app.modules.players.models import PlayerCatalog
from app.utils.pagination import PageParams

RARITY_SORT_ORDER = {
    "common": 1,
    "rare": 2,
    "special": 3,
    "world_class": 4,
    "icon": 5,
    "legend": 6,
}


def _effective_position():
    return func.coalesce(PlayerCard.position, PlayerCatalog.primary_position)


def _rarity_rank():
    return case(
        RARITY_SORT_ORDER,
        value=PlayerCard.rarity,
        else_=0,
    )


def _cards_query(
    *,
    search: str | None,
    position: str | None,
    nationality: str | None,
    club: str | None,
    league: str | None,
    rarity: str | None,
    min_rating: int | None,
    max_rating: int | None,
) -> Select:
    stmt = (
        select(PlayerCard, PlayerCatalog)
        .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
        .where(PlayerCard.is_active.is_(True))
    )

    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                PlayerCatalog.full_name.ilike(pattern),
                PlayerCatalog.short_name.ilike(pattern),
            )
        )
    if position:
        stmt = stmt.where(
            or_(
                PlayerCard.position == position,
                (
                    PlayerCard.position.is_(None)
                    & or_(
                        PlayerCatalog.primary_position == position,
                        PlayerCatalog.secondary_positions.contains(
                            [position]
                        ),
                    )
                ),
            )
        )
    if nationality:
        stmt = stmt.where(PlayerCatalog.nationality == nationality)
    if club:
        stmt = stmt.where(PlayerCatalog.current_club == club)
    if league:
        stmt = stmt.where(PlayerCatalog.league == league)
    if rarity:
        stmt = stmt.where(PlayerCard.rarity == rarity)
    if min_rating is not None:
        stmt = stmt.where(PlayerCard.overall_rating >= min_rating)
    if max_rating is not None:
        stmt = stmt.where(PlayerCard.overall_rating <= max_rating)

    return stmt


def _apply_sort(stmt: Select, sort: str) -> Select:
    if sort == "rating_asc":
        return stmt.order_by(
            PlayerCard.overall_rating.asc(),
            PlayerCatalog.full_name,
            PlayerCard.id,
        )
    if sort == "name_asc":
        return stmt.order_by(
            PlayerCatalog.full_name,
            PlayerCard.overall_rating.desc(),
            PlayerCard.id,
        )
    if sort == "rarity_asc":
        return stmt.order_by(
            _rarity_rank().asc(),
            PlayerCard.overall_rating.desc(),
            PlayerCard.id,
        )
    if sort == "rarity_desc":
        return stmt.order_by(
            _rarity_rank().desc(),
            PlayerCard.overall_rating.desc(),
            PlayerCard.id,
        )
    if sort == "position_asc":
        return stmt.order_by(
            _effective_position().asc(),
            PlayerCard.overall_rating.desc(),
            PlayerCard.id,
        )
    return stmt.order_by(
        PlayerCard.overall_rating.desc(),
        PlayerCatalog.full_name,
        PlayerCard.id,
    )


async def list_cards(
    db: AsyncSession,
    *,
    search: str | None,
    position: str | None,
    nationality: str | None,
    club: str | None,
    league: str | None,
    rarity: str | None,
    min_rating: int | None,
    max_rating: int | None,
    sort: str,
    page: PageParams,
) -> tuple[list[tuple[PlayerCard, PlayerCatalog]], int]:
    stmt = _cards_query(
        search=search,
        position=position,
        nationality=nationality,
        club=club,
        league=league,
        rarity=rarity,
        min_rating=min_rating,
        max_rating=max_rating,
    )

    count_stmt = select(func.count()).select_from(
        stmt.with_only_columns(PlayerCard.id).subquery()
    )
    total = int(await db.scalar(count_stmt) or 0)

    result = await db.execute(
        _apply_sort(stmt, sort).offset(page.offset).limit(page.limit)
    )
    return [(card, player) for card, player in result.all()], total


async def get_card_with_player(
    db: AsyncSession, card_id: UUID
) -> tuple[PlayerCard, PlayerCatalog] | None:
    result = await db.execute(
        select(PlayerCard, PlayerCatalog)
        .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
        .where(PlayerCard.id == card_id)
    )
    row = result.first()
    if row is None:
        return None
    return row[0], row[1]


async def list_active_cards_for_player(
    db: AsyncSession, player_id: UUID
) -> list[PlayerCard]:
    result = await db.execute(
        select(PlayerCard)
        .where(
            PlayerCard.player_id == player_id,
            PlayerCard.is_active.is_(True),
        )
        .order_by(PlayerCard.overall_rating.desc(), PlayerCard.id)
    )
    return list(result.scalars().all())


async def get_user_cards_by_ids(
    db: AsyncSession, user_id: UUID, card_ids: list[UUID]
) -> list[tuple[UserCard, PlayerCard, PlayerCatalog]]:
    if not card_ids:
        return []
    result = await db.execute(
        select(UserCard, PlayerCard, PlayerCatalog)
        .join(PlayerCard, UserCard.card_id == PlayerCard.id)
        .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
        .where(UserCard.user_id == user_id, UserCard.id.in_(card_ids))
    )
    return [(user_card, card, player) for user_card, card, player in result.all()]


def _collection_query(
    *,
    user_id: UUID,
    search: str | None,
    position: str | None,
    nationality: str | None,
    club: str | None,
    rarity: str | None,
    min_rating: int | None,
    max_rating: int | None,
) -> Select:
    stmt = (
        select(UserCard, PlayerCard, PlayerCatalog)
        .join(PlayerCard, UserCard.card_id == PlayerCard.id)
        .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
        .where(UserCard.user_id == user_id, UserCard.is_active.is_(True))
    )

    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                PlayerCatalog.full_name.ilike(pattern),
                PlayerCatalog.short_name.ilike(pattern),
                PlayerCard.card_name.ilike(pattern),
            )
        )
    if position:
        stmt = stmt.where(
            or_(
                PlayerCard.position == position,
                (
                    PlayerCard.position.is_(None)
                    & or_(
                        PlayerCatalog.primary_position == position,
                        PlayerCatalog.secondary_positions.contains(
                            [position]
                        ),
                    )
                ),
            )
        )
    if nationality:
        stmt = stmt.where(PlayerCatalog.nationality == nationality)
    if club:
        stmt = stmt.where(PlayerCatalog.current_club == club)
    if rarity:
        stmt = stmt.where(PlayerCard.rarity == rarity)
    if min_rating is not None:
        stmt = stmt.where(PlayerCard.overall_rating >= min_rating)
    if max_rating is not None:
        stmt = stmt.where(PlayerCard.overall_rating <= max_rating)

    return stmt


def _apply_collection_sort(stmt: Select, sort: str) -> Select:
    if sort == "rating_asc":
        return stmt.order_by(
            PlayerCard.overall_rating.asc(),
            PlayerCatalog.full_name,
            UserCard.acquired_at.desc(),
        )
    if sort == "name_asc":
        return stmt.order_by(
            PlayerCatalog.full_name,
            PlayerCard.overall_rating.desc(),
            UserCard.acquired_at.desc(),
        )
    if sort == "acquired_desc":
        return stmt.order_by(UserCard.acquired_at.desc(), UserCard.id)
    if sort == "rarity_asc":
        return stmt.order_by(
            _rarity_rank().asc(),
            PlayerCard.overall_rating.desc(),
            UserCard.acquired_at.desc(),
        )
    if sort == "rarity_desc":
        return stmt.order_by(
            _rarity_rank().desc(),
            PlayerCard.overall_rating.desc(),
            UserCard.acquired_at.desc(),
        )
    if sort == "position_asc":
        return stmt.order_by(
            _effective_position().asc(),
            PlayerCard.overall_rating.desc(),
            UserCard.acquired_at.desc(),
        )
    return stmt.order_by(
        PlayerCard.overall_rating.desc(),
        PlayerCatalog.full_name,
        UserCard.acquired_at.desc(),
    )


async def list_user_cards(
    db: AsyncSession,
    *,
    user_id: UUID,
    search: str | None,
    position: str | None,
    nationality: str | None,
    club: str | None,
    rarity: str | None,
    min_rating: int | None,
    max_rating: int | None,
    sort: str,
    page: PageParams,
) -> tuple[list[tuple[UserCard, PlayerCard, PlayerCatalog]], int]:
    stmt = _collection_query(
        user_id=user_id,
        search=search,
        position=position,
        nationality=nationality,
        club=club,
        rarity=rarity,
        min_rating=min_rating,
        max_rating=max_rating,
    )

    count_stmt = select(func.count()).select_from(
        stmt.with_only_columns(UserCard.id).subquery()
    )
    total = int(await db.scalar(count_stmt) or 0)

    result = await db.execute(
        _apply_collection_sort(stmt, sort).offset(page.offset).limit(page.limit)
    )
    return [
        (user_card, card, player) for user_card, card, player in result.all()
    ], total


async def get_collection_summary(
    db: AsyncSession, *, user_id: UUID
) -> tuple[
    int,
    int,
    int | None,
    float | None,
    dict[str, int],
    tuple[UserCard, PlayerCard, PlayerCatalog] | None,
]:
    owned = (
        select(
            UserCard.id.label("user_card_id"),
            UserCard.card_id.label("card_id"),
            PlayerCard.rarity.label("rarity"),
            PlayerCard.overall_rating.label("overall_rating"),
        )
        .join(PlayerCard, UserCard.card_id == PlayerCard.id)
        .where(UserCard.user_id == user_id, UserCard.is_active.is_(True))
        .subquery()
    )

    total, unique, best_rating, average_rating = (
        await db.execute(
            select(
                func.count(owned.c.user_card_id),
                func.count(distinct(owned.c.card_id)),
                func.max(owned.c.overall_rating),
                func.avg(owned.c.overall_rating),
            )
        )
    ).one()

    rarity_rows = (
        await db.execute(
            select(owned.c.rarity, func.count())
            .group_by(owned.c.rarity)
            .order_by(func.count().desc())
        )
    ).all()

    best_row = (
        await db.execute(
            select(UserCard, PlayerCard, PlayerCatalog)
            .join(PlayerCard, UserCard.card_id == PlayerCard.id)
            .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
            .where(
                UserCard.user_id == user_id,
                UserCard.is_active.is_(True),
            )
            .order_by(
                PlayerCard.overall_rating.desc(),
                UserCard.acquired_at.desc(),
                UserCard.id,
            )
            .limit(1)
        )
    ).first()

    return (
        int(total or 0),
        int(unique or 0),
        int(best_rating) if best_rating is not None else None,
        float(average_rating) if average_rating is not None else None,
        {str(rarity): int(count) for rarity, count in rarity_rows},
        (best_row[0], best_row[1], best_row[2]) if best_row else None,
    )


async def get_user_card(
    db: AsyncSession, user_id: UUID, user_card_id: UUID
) -> tuple[UserCard, PlayerCard, PlayerCatalog] | None:
    result = await db.execute(
        select(UserCard, PlayerCard, PlayerCatalog)
        .join(PlayerCard, UserCard.card_id == PlayerCard.id)
        .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
        .where(
            UserCard.id == user_card_id,
            UserCard.user_id == user_id,
        )
    )
    row = result.first()
    if row is None:
        return None
    return row[0], row[1], row[2]


async def list_duplicate_groups(
    db: AsyncSession, *, user_id: UUID, page: PageParams
) -> tuple[list[tuple[PlayerCard, PlayerCatalog, list[UserCard], int]], int]:
    grouped = (
        select(
            UserCard.card_id,
            func.count().label("count"),
            func.min(UserCard.acquired_at).label("first_acquired"),
        )
        .where(UserCard.user_id == user_id, UserCard.is_active.is_(True))
        .group_by(UserCard.card_id)
        .having(func.count() > 1)
    )

    total = int(
        await db.scalar(select(func.count()).select_from(grouped.subquery())) or 0
    )
    if total == 0:
        return [], 0

    page_rows = (
        await db.execute(
            grouped.order_by(
                func.min(UserCard.acquired_at).desc(), UserCard.card_id
            )
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    card_ids = [row[0] for row in page_rows]
    if not card_ids:
        return [], total

    card_rows = (
        await db.execute(
            select(PlayerCard, PlayerCatalog)
            .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
            .where(PlayerCard.id.in_(card_ids))
        )
    ).all()
    cards_by_id = {card.id: (card, player) for card, player in card_rows}

    instance_rows = (
        (
            await db.execute(
                select(UserCard)
                .where(
                    UserCard.user_id == user_id,
                    UserCard.is_active.is_(True),
                    UserCard.card_id.in_(card_ids),
                )
                .order_by(UserCard.acquired_at, UserCard.id)
            )
        )
        .scalars()
        .all()
    )
    instances_by_card: dict[UUID, list[UserCard]] = defaultdict(list)
    for instance in instance_rows:
        instances_by_card[instance.card_id].append(instance)

    groups: list[tuple[PlayerCard, PlayerCatalog, list[UserCard], int]] = []
    for card_id, count in ((row[0], row[1]) for row in page_rows):
        pair = cards_by_id.get(card_id)
        if pair is None:
            continue
        groups.append(
            (pair[0], pair[1], instances_by_card[card_id], int(count))
        )

    return groups, total
