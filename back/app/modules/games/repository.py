from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import GameSessionStatus
from app.modules.games.models import GameResult, GameSession, GameType
from app.modules.profiles.models import Profile


async def list_active_game_types(db: AsyncSession) -> list[GameType]:
    result = await db.execute(
        select(GameType)
        .where(GameType.is_active.is_(True))
        .order_by(GameType.name, GameType.code)
    )
    return list(result.scalars().all())


async def get_game_type_by_code(
    db: AsyncSession, code: str
) -> GameType | None:
    result = await db.execute(select(GameType).where(GameType.code == code))
    return result.scalar_one_or_none()


async def get_game_type_by_id(
    db: AsyncSession, game_type_id: UUID
) -> GameType | None:
    result = await db.execute(
        select(GameType).where(GameType.id == game_type_id)
    )
    return result.scalar_one_or_none()


async def count_sessions_since(
    db: AsyncSession,
    *,
    user_id: UUID,
    game_type_id: UUID,
    since: datetime,
) -> int:
    return int(
        await db.scalar(
            select(func.count())
            .select_from(GameSession)
            .where(
                GameSession.user_id == user_id,
                GameSession.game_type_id == game_type_id,
                GameSession.started_at >= since,
            )
        )
        or 0
    )


async def count_completed_results_since(
    db: AsyncSession,
    *,
    user_id: UUID,
    game_type_id: UUID,
    since: datetime,
    mode: str | None = None,
) -> int:
    conditions = [
        GameResult.user_id == user_id,
        GameResult.game_type_id == game_type_id,
        GameResult.created_at >= since,
    ]
    if mode is not None:
        conditions.append(GameSession.mode == mode)
    return int(
        await db.scalar(
            select(func.count())
            .select_from(GameResult)
            .join(GameSession, GameResult.session_id == GameSession.id)
            .where(*conditions)
        )
        or 0
    )


async def get_session_for_update(
    db: AsyncSession, user_id: UUID, session_id: UUID
) -> GameSession | None:
    result = await db.execute(
        select(GameSession)
        .where(
            GameSession.id == session_id,
            GameSession.user_id == user_id,
        )
        .with_for_update()
    )
    return result.scalar_one_or_none()


async def get_active_session_for_user_game(
    db: AsyncSession,
    *,
    user_id: UUID,
    game_type_id: UUID,
) -> GameSession | None:
    result = await db.execute(
        select(GameSession)
        .where(
            GameSession.user_id == user_id,
            GameSession.game_type_id == game_type_id,
            GameSession.status == GameSessionStatus.STARTED.value,
        )
        .order_by(GameSession.started_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def get_result_by_session(
    db: AsyncSession, session_id: UUID
) -> GameResult | None:
    result = await db.execute(
        select(GameResult).where(GameResult.session_id == session_id)
    )
    return result.scalar_one_or_none()


async def expire_stale_sessions(
    db: AsyncSession, now: datetime
) -> int:
    result = await db.execute(
        update(GameSession)
        .where(
            GameSession.status == GameSessionStatus.STARTED.value,
            GameSession.expires_at <= now,
        )
        .values(status=GameSessionStatus.EXPIRED.value)
    )
    return int(result.rowcount or 0)


async def expire_stale_sessions_for_user_game(
    db: AsyncSession,
    *,
    user_id: UUID,
    game_type_id: UUID,
    now: datetime,
) -> int:
    result = await db.execute(
        update(GameSession)
        .where(
            GameSession.user_id == user_id,
            GameSession.game_type_id == game_type_id,
            GameSession.status == GameSessionStatus.STARTED.value,
            GameSession.expires_at <= now,
        )
        .values(status=GameSessionStatus.EXPIRED.value)
    )
    return int(result.rowcount or 0)


async def increment_total_games(db: AsyncSession, user_id: UUID) -> None:
    await db.execute(
        update(Profile)
        .where(Profile.user_id == user_id)
        .values(total_games=Profile.total_games + 1)
    )
