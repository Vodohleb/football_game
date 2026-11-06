from uuid import UUID

from sqlalchemy import exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.modules.cards.models import PlayerCard
from app.modules.players.models import (
    PlayerAttribute,
    PlayerCareerEntry,
    PlayerCatalog,
    PlayerFact,
)
from app.utils.pagination import PageParams
from app.utils.text import transliterate_cyrillic


def _player_query(
    *,
    name: str | None,
    position: str | None,
    nationality: str | None,
    club: str | None,
    league: str | None,
    min_rating: int | None,
    max_rating: int | None,
    rarity: str | None,
) -> Select:
    stmt = select(PlayerCatalog).where(PlayerCatalog.is_active.is_(True))

    if name:
        terms = {name.strip(), transliterate_cyrillic(name.strip())}
        clauses = [
            column.ilike(f"%{term}%")
            for term in terms
            if term
            for column in (
                PlayerCatalog.full_name,
                PlayerCatalog.short_name,
            )
        ]
        if clauses:
            stmt = stmt.where(or_(*clauses))
    if position:
        stmt = stmt.where(
            or_(
                PlayerCatalog.primary_position == position,
                PlayerCatalog.secondary_positions.contains([position]),
            )
        )
    if nationality:
        stmt = stmt.where(PlayerCatalog.nationality == nationality)
    if club:
        stmt = stmt.where(PlayerCatalog.current_club == club)
    if league:
        stmt = stmt.where(PlayerCatalog.league == league)

    card_conditions = []
    if rarity is not None:
        card_conditions.append(PlayerCard.rarity == rarity)
    if min_rating is not None:
        card_conditions.append(PlayerCard.overall_rating >= min_rating)
    if max_rating is not None:
        card_conditions.append(PlayerCard.overall_rating <= max_rating)

    if card_conditions:
        stmt = stmt.where(
            exists(
                select(PlayerCard.id).where(
                    PlayerCard.player_id == PlayerCatalog.id,
                    PlayerCard.is_active.is_(True),
                    *card_conditions,
                )
            )
        )

    return stmt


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
    rarity: str | None,
    page: PageParams,
) -> tuple[list[PlayerCatalog], int]:
    stmt = _player_query(
        name=name,
        position=position,
        nationality=nationality,
        club=club,
        league=league,
        min_rating=min_rating,
        max_rating=max_rating,
        rarity=rarity,
    )

    count_stmt = select(func.count()).select_from(
        stmt.with_only_columns(PlayerCatalog.id).subquery()
    )
    total = int(await db.scalar(count_stmt) or 0)

    result = await db.execute(
        stmt.order_by(PlayerCatalog.full_name, PlayerCatalog.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    return list(result.scalars().all()), total


async def get_player(db: AsyncSession, player_id: UUID) -> PlayerCatalog | None:
    result = await db.execute(
        select(PlayerCatalog).where(PlayerCatalog.id == player_id)
    )
    return result.scalar_one_or_none()


async def list_career_entries(
    db: AsyncSession, player_id: UUID
) -> list[PlayerCareerEntry]:
    result = await db.execute(
        select(PlayerCareerEntry)
        .where(
            PlayerCareerEntry.player_id == player_id,
            PlayerCareerEntry.is_active.is_(True),
        )
        .order_by(
            PlayerCareerEntry.start_date.desc().nulls_last(),
            PlayerCareerEntry.team_name,
        )
    )
    return list(result.scalars().all())


async def list_attributes(
    db: AsyncSession, player_id: UUID
) -> list[PlayerAttribute]:
    result = await db.execute(
        select(PlayerAttribute)
        .where(PlayerAttribute.player_id == player_id)
        .order_by(PlayerAttribute.attribute_version.desc())
    )
    return list(result.scalars().all())


async def list_facts(db: AsyncSession, player_id: UUID) -> list[PlayerFact]:
    result = await db.execute(
        select(PlayerFact)
        .where(PlayerFact.player_id == player_id, PlayerFact.is_active.is_(True))
        .order_by(PlayerFact.verified_at.desc().nulls_last(), PlayerFact.id)
    )
    return list(result.scalars().all())


async def list_nationalities(db: AsyncSession) -> list[str]:
    result = await db.execute(
        select(PlayerCatalog.nationality)
        .where(PlayerCatalog.is_active.is_(True))
        .distinct()
        .order_by(PlayerCatalog.nationality)
    )
    return [value for value in result.scalars().all() if value]


async def list_leagues(db: AsyncSession) -> list[str]:
    result = await db.execute(
        select(PlayerCatalog.league)
        .where(PlayerCatalog.is_active.is_(True))
        .distinct()
        .order_by(PlayerCatalog.league)
    )
    return [value for value in result.scalars().all() if value]


async def list_clubs(db: AsyncSession) -> list[str]:
    result = await db.execute(
        select(PlayerCatalog.current_club)
        .where(PlayerCatalog.is_active.is_(True))
        .distinct()
        .order_by(PlayerCatalog.current_club)
    )
    return [value for value in result.scalars().all() if value]
