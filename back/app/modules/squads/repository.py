from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.squads.models import Squad, SquadPlayer


async def list_squads(db: AsyncSession, user_id: UUID) -> list[Squad]:
    result = await db.execute(
        select(Squad)
        .where(Squad.user_id == user_id)
        .order_by(Squad.created_at, Squad.id)
    )
    return list(result.scalars().all())


async def count_squads(db: AsyncSession, user_id: UUID) -> int:
    return int(
        await db.scalar(
            select(func.count())
            .select_from(Squad)
            .where(Squad.user_id == user_id)
        )
        or 0
    )


async def get_squad(
    db: AsyncSession, user_id: UUID, squad_id: UUID
) -> Squad | None:
    result = await db.execute(
        select(Squad).where(Squad.id == squad_id, Squad.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def deactivate_all_squads(db: AsyncSession, user_id: UUID) -> None:
    await db.execute(
        update(Squad)
        .where(Squad.user_id == user_id, Squad.is_active.is_(True))
        .values(is_active=False)
    )


async def list_squad_players(
    db: AsyncSession, squad_id: UUID
) -> list[SquadPlayer]:
    result = await db.execute(
        select(SquadPlayer)
        .where(SquadPlayer.squad_id == squad_id)
        .order_by(SquadPlayer.slot_id)
    )
    return list(result.scalars().all())


async def count_players_by_squads(
    db: AsyncSession, squad_ids: list[UUID]
) -> dict[UUID, int]:
    if not squad_ids:
        return {}
    result = await db.execute(
        select(SquadPlayer.squad_id, func.count())
        .where(SquadPlayer.squad_id.in_(squad_ids))
        .group_by(SquadPlayer.squad_id)
    )
    return {squad_id: int(count) for squad_id, count in result.all()}


async def delete_squad_players(db: AsyncSession, squad_id: UUID) -> None:
    players = await list_squad_players(db, squad_id)
    for player in players:
        await db.delete(player)
