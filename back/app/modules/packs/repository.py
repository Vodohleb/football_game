from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.packs.models import Pack, PackOpening
from app.utils.pagination import PageParams


def _availability_conditions(now: datetime) -> list:
    return [
        Pack.is_active.is_(True),
        or_(Pack.available_from.is_(None), Pack.available_from <= now),
        or_(Pack.available_to.is_(None), Pack.available_to >= now),
    ]


async def list_available_packs(
    db: AsyncSession, *, now: datetime, page: PageParams
) -> tuple[list[Pack], int]:
    conditions = _availability_conditions(now)

    total = int(
        await db.scalar(select(func.count()).select_from(Pack).where(*conditions))
        or 0
    )
    result = await db.execute(
        select(Pack)
        .where(*conditions)
        .order_by(Pack.price, Pack.name, Pack.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    return list(result.scalars().all()), total


async def count_openings_since(
    db: AsyncSession,
    *,
    user_id: UUID,
    pack_id: UUID,
    since: datetime | None,
) -> int:
    conditions = [
        PackOpening.user_id == user_id,
        PackOpening.pack_id == pack_id,
    ]
    if since is not None:
        conditions.append(PackOpening.created_at >= since)
    return int(
        await db.scalar(
            select(func.count())
            .select_from(PackOpening)
            .where(*conditions)
        )
        or 0
    )


async def get_pack(db: AsyncSession, pack_id: UUID) -> Pack | None:
    result = await db.execute(select(Pack).where(Pack.id == pack_id))
    return result.scalar_one_or_none()


async def get_opening_by_key(
    db: AsyncSession, user_id: UUID, idempotency_key: str
) -> tuple[PackOpening, Pack] | None:
    result = await db.execute(
        select(PackOpening, Pack)
        .join(Pack, PackOpening.pack_id == Pack.id)
        .where(
            PackOpening.user_id == user_id,
            PackOpening.idempotency_key == idempotency_key,
        )
    )
    row = result.first()
    if row is None:
        return None
    return row[0], row[1]


async def list_openings(
    db: AsyncSession, *, user_id: UUID, page: PageParams
) -> tuple[list[tuple[PackOpening, Pack]], int]:
    total = int(
        await db.scalar(
            select(func.count())
            .select_from(PackOpening)
            .where(PackOpening.user_id == user_id)
        )
        or 0
    )
    result = await db.execute(
        select(PackOpening, Pack)
        .join(Pack, PackOpening.pack_id == Pack.id)
        .where(PackOpening.user_id == user_id)
        .order_by(PackOpening.created_at.desc(), PackOpening.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    return [(opening, pack) for opening, pack in result.all()], total
