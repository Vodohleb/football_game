from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AccountStatus
from app.modules.games.models import GameType
from app.modules.ratings.models import Season, UserRating
from app.modules.users.models import User


async def get_user_rating(
    db: AsyncSession, user_id: UUID, game_type_id: UUID | None
) -> UserRating | None:
    stmt = select(UserRating).where(UserRating.user_id == user_id)
    if game_type_id is None:
        stmt = stmt.where(UserRating.game_type_id.is_(None))
    else:
        stmt = stmt.where(UserRating.game_type_id == game_type_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_user_rating_for_update(
    db: AsyncSession, user_id: UUID, game_type_id: UUID | None
) -> UserRating | None:
    stmt = select(UserRating).where(UserRating.user_id == user_id)
    if game_type_id is None:
        stmt = stmt.where(UserRating.game_type_id.is_(None))
    else:
        stmt = stmt.where(UserRating.game_type_id == game_type_id)
    result = await db.execute(stmt.with_for_update())
    return result.scalar_one_or_none()


async def list_user_game_ratings(
    db: AsyncSession, user_id: UUID
) -> list[tuple[UserRating, GameType]]:
    result = await db.execute(
        select(UserRating, GameType)
        .join(GameType, UserRating.game_type_id == GameType.id)
        .where(
            UserRating.user_id == user_id,
            UserRating.game_type_id.is_not(None),
        )
        .order_by(UserRating.rating.desc(), GameType.code)
    )
    return [(rating, game_type) for rating, game_type in result.all()]


async def get_active_season(db: AsyncSession) -> Season | None:
    result = await db.execute(
        select(Season).where(Season.is_active.is_(True)).limit(1)
    )
    return result.scalar_one_or_none()


async def deactivate_active_seasons(db: AsyncSession) -> None:
    await db.execute(
        update(Season)
        .where(Season.is_active.is_(True))
        .values(is_active=False)
    )


async def count_higher_global(db: AsyncSession, rating: int) -> int:
    return int(
        await db.scalar(
            select(func.count())
            .select_from(UserRating)
            .join(User, UserRating.user_id == User.id)
            .where(
                UserRating.game_type_id.is_(None),
                UserRating.rating > rating,
                User.status == AccountStatus.ACTIVE.value,
            )
        )
        or 0
    )


async def count_higher_game(
    db: AsyncSession, game_type_id: UUID, rating: int
) -> int:
    return int(
        await db.scalar(
            select(func.count())
            .select_from(UserRating)
            .join(User, UserRating.user_id == User.id)
            .where(
                UserRating.game_type_id == game_type_id,
                UserRating.rating > rating,
                User.status == AccountStatus.ACTIVE.value,
            )
        )
        or 0
    )
