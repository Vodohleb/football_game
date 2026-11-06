from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.pvp.models import (
    PvpMatch,
    PvpMatchPlayer,
    PvpRoom,
    PvpRoomMember,
)
from app.modules.users.models import User


async def get_room(db: AsyncSession, room_id: UUID) -> PvpRoom | None:
    result = await db.execute(select(PvpRoom).where(PvpRoom.id == room_id))
    return result.scalar_one_or_none()


async def get_room_for_update(
    db: AsyncSession, room_id: UUID
) -> PvpRoom | None:
    result = await db.execute(
        select(PvpRoom).where(PvpRoom.id == room_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def get_room_by_code_for_update(
    db: AsyncSession, code: str
) -> PvpRoom | None:
    result = await db.execute(
        select(PvpRoom).where(PvpRoom.code == code).with_for_update()
    )
    return result.scalar_one_or_none()


async def list_members(
    db: AsyncSession, room_id: UUID
) -> list[tuple[PvpRoomMember, User]]:
    result = await db.execute(
        select(PvpRoomMember, User)
        .join(User, PvpRoomMember.user_id == User.id)
        .where(
            PvpRoomMember.room_id == room_id,
            PvpRoomMember.status != "LEFT",
        )
        .order_by(PvpRoomMember.joined_at)
    )
    return [(member, user) for member, user in result.all()]


async def get_member(
    db: AsyncSession, room_id: UUID, user_id: UUID
) -> PvpRoomMember | None:
    result = await db.execute(
        select(PvpRoomMember).where(
            PvpRoomMember.room_id == room_id,
            PvpRoomMember.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def get_match_by_room(
    db: AsyncSession, room_id: UUID, *, for_update: bool = False
) -> PvpMatch | None:
    stmt = select(PvpMatch).where(PvpMatch.room_id == room_id)
    if for_update:
        stmt = stmt.with_for_update()
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_match(db: AsyncSession, match_id: UUID) -> PvpMatch | None:
    result = await db.execute(select(PvpMatch).where(PvpMatch.id == match_id))
    return result.scalar_one_or_none()


async def list_match_players(
    db: AsyncSession, match_id: UUID
) -> list[tuple[PvpMatchPlayer, User]]:
    result = await db.execute(
        select(PvpMatchPlayer, User)
        .join(User, PvpMatchPlayer.user_id == User.id)
        .where(PvpMatchPlayer.match_id == match_id)
        .order_by(PvpMatchPlayer.created_at, PvpMatchPlayer.user_id)
    )
    return [(player, user) for player, user in result.all()]


async def get_match_player(
    db: AsyncSession, match_id: UUID, user_id: UUID
) -> PvpMatchPlayer | None:
    result = await db.execute(
        select(PvpMatchPlayer).where(
            PvpMatchPlayer.match_id == match_id,
            PvpMatchPlayer.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def expire_room(
    db: AsyncSession, room: PvpRoom, now: datetime
) -> None:
    if room.status == "WAITING" and room.expires_at <= now:
        room.status = "EXPIRED"
        await db.commit()
