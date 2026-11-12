from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AccountStatus, RatingReason
from app.core.exceptions import NotFoundError
from app.modules.games.models import GameResult, GameSession, GameType
from app.modules.profiles.models import Profile
from app.modules.ratings import repository as repo
from app.modules.ratings.models import RatingHistory, UserRating
from app.modules.ratings.schemas import (
    DailyLeaderboardEntry,
    GameRatingEntry,
    LeaderboardEntry,
    MyLeaderboard,
    SeasonRead,
    WeeklyLeaderboardEntry,
)
from app.modules.users.models import User
from app.services import rating_service
from app.services.leaderboard_cache import get_cached, set_cached
from app.utils.pagination import PageParams, build_meta
from app.utils.time import utcnow

WEEKLY_WINDOW_DAYS = 7


def _win_rate(wins: int, matches: int) -> float:
    if matches <= 0:
        return 0.0
    return round(wins / matches * 100, 2)


async def _rating_rows(
    db: AsyncSession, game_type_id: UUID | None, page: PageParams
):
    conditions = [User.status == AccountStatus.ACTIVE.value]
    if game_type_id is None:
        conditions.append(UserRating.game_type_id.is_(None))
    else:
        conditions.append(UserRating.game_type_id == game_type_id)

    base = (
        select(UserRating, User, Profile)
        .join(User, UserRating.user_id == User.id)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(*conditions)
    )
    total = int(
        await db.scalar(
            select(func.count()).select_from(
                base.with_only_columns(UserRating.id).subquery()
            )
        )
        or 0
    )
    rows = (
        await db.execute(
            base.order_by(
                UserRating.rating.desc(),
                UserRating.matches_played.desc(),
                UserRating.updated_at,
                UserRating.id,
            )
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    return rows, total


def _entries(rows, page: PageParams) -> list[dict]:
    entries: list[dict] = []
    for index, (rating, user, profile) in enumerate(rows):
        entry = LeaderboardEntry(
            rank=page.offset + index + 1,
            user_id=user.id,
            username=user.username,
            display_name=profile.display_name if profile else None,
            avatar_url=profile.avatar_url if profile else None,
            level=profile.level if profile else 1,
            rating=rating.rating,
            matches_played=rating.matches_played,
            wins=rating.wins,
            losses=rating.losses,
            draws=rating.draws,
            win_rate=_win_rate(rating.wins, rating.matches_played),
        )
        entries.append(entry.model_dump(mode="json"))
    return entries


async def get_global_leaderboard(
    db: AsyncSession, page: PageParams
) -> tuple[list[dict], dict]:
    cache_key = f"lb:global:{page.page}:{page.limit}"
    cached = await get_cached(cache_key)
    if cached is not None:
        return cached["data"], cached["meta"]

    rows, total = await _rating_rows(db, None, page)
    entries = _entries(rows, page)
    meta = build_meta(page.page, page.limit, total)
    meta["scope"] = "global"

    await set_cached(cache_key, {"data": entries, "meta": meta})
    return entries, meta


async def get_game_leaderboard(
    db: AsyncSession, game_code: str, page: PageParams
) -> tuple[list[dict], dict]:
    game_type = await db.scalar(
        select(GameType).where(
            GameType.code == game_code,
            GameType.is_active.is_(True),
        )
    )
    if game_type is None:
        raise NotFoundError("Game not found")

    cache_key = f"lb:game:{game_code}:{page.page}:{page.limit}"
    cached = await get_cached(cache_key)
    if cached is not None:
        return cached["data"], cached["meta"]

    rows, total = await _rating_rows(db, game_type.id, page)
    entries = _entries(rows, page)
    meta = build_meta(page.page, page.limit, total)
    meta["scope"] = "game"
    meta["game_code"] = game_type.code
    meta["game_name"] = game_type.name

    await set_cached(cache_key, {"data": entries, "meta": meta})
    return entries, meta


async def get_daily_leaderboard(
    db: AsyncSession, game_code: str, page: PageParams
) -> tuple[list[dict], dict]:
    """Per-game Daily Challenge ranking for the current UTC day."""

    game_type = await db.scalar(
        select(GameType).where(
            GameType.code == game_code,
            GameType.is_active.is_(True),
        )
    )
    if game_type is None:
        raise NotFoundError("Game not found")

    day_start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    cache_key = (
        f"lb:daily:{game_code}:{day_start.date().isoformat()}:"
        f"{page.page}:{page.limit}"
    )
    cached = await get_cached(cache_key)
    if cached is not None:
        return cached["data"], cached["meta"]

    scores = (
        select(
            GameResult.user_id.label("user_id"),
            func.max(GameResult.score).label("score"),
            func.min(GameResult.created_at).label("completed_at"),
        )
        .join(GameSession, GameSession.id == GameResult.session_id)
        .where(
            GameSession.game_type_id == game_type.id,
            GameSession.mode == "daily",
            GameResult.created_at >= day_start,
        )
        .group_by(GameResult.user_id)
        .subquery()
    )
    base = (
        select(
            scores.c.user_id,
            User.username,
            Profile.display_name,
            Profile.avatar_url,
            func.coalesce(Profile.level, 1),
            scores.c.score,
            scores.c.completed_at,
        )
        .join(User, User.id == scores.c.user_id)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(User.status == AccountStatus.ACTIVE.value)
    )
    total = int(
        await db.scalar(
            select(func.count()).select_from(
                base.with_only_columns(scores.c.user_id).subquery()
            )
        )
        or 0
    )
    rows = (
        await db.execute(
            base.order_by(
                scores.c.score.desc(),
                scores.c.completed_at.asc(),
                User.username,
            )
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()

    entries = [
        DailyLeaderboardEntry(
            rank=page.offset + index + 1,
            user_id=user_id,
            username=username,
            display_name=display_name,
            avatar_url=avatar_url,
            level=level or 1,
            score=int(score or 0),
            completed_at=completed_at,
        ).model_dump(mode="json")
        for index, (
            user_id,
            username,
            display_name,
            avatar_url,
            level,
            score,
            completed_at,
        ) in enumerate(rows)
    ]
    meta = build_meta(page.page, page.limit, total)
    meta["scope"] = "daily"
    meta["game_code"] = game_type.code
    meta["game_name"] = game_type.name
    meta["date"] = day_start.date().isoformat()

    await set_cached(cache_key, {"data": entries, "meta": meta})
    return entries, meta


async def get_weekly_leaderboard(
    db: AsyncSession, page: PageParams
) -> tuple[list[dict], dict]:
    cache_key = f"lb:weekly:{page.page}:{page.limit}"
    cached = await get_cached(cache_key)
    if cached is not None:
        return cached["data"], cached["meta"]

    since = utcnow() - timedelta(days=WEEKLY_WINDOW_DAYS)
    delta = func.sum(RatingHistory.delta).label("delta")
    matches = func.count(RatingHistory.id).label("matches")

    base = (
        select(
            User.id,
            User.username,
            Profile.display_name,
            Profile.avatar_url,
            Profile.level,
            delta,
            matches,
        )
        .join(User, RatingHistory.user_id == User.id)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(
            RatingHistory.created_at >= since,
            RatingHistory.reason == RatingReason.MATCH.value,
            User.status == AccountStatus.ACTIVE.value,
        )
        .group_by(
            User.id,
            User.username,
            Profile.display_name,
            Profile.avatar_url,
            Profile.level,
        )
    )
    total = int(
        await db.scalar(
            select(func.count()).select_from(
                base.with_only_columns(User.id).subquery()
            )
        )
        or 0
    )
    rows = (
        await db.execute(
            base.order_by(
                delta.desc(), matches.desc(), User.username
            )
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()

    entries = [
        WeeklyLeaderboardEntry(
            rank=page.offset + index + 1,
            user_id=user_id,
            username=username,
            display_name=display_name,
            avatar_url=avatar_url,
            level=level or 1,
            rating_delta=int(row_delta or 0),
            matches=int(row_matches or 0),
        ).model_dump(mode="json")
        for index, (
            user_id,
            username,
            display_name,
            avatar_url,
            level,
            row_delta,
            row_matches,
        ) in enumerate(rows)
    ]

    meta = build_meta(page.page, page.limit, total)
    meta["scope"] = "weekly"
    meta["window_days"] = WEEKLY_WINDOW_DAYS

    await set_cached(cache_key, {"data": entries, "meta": meta})
    return entries, meta


async def get_season_leaderboard(
    db: AsyncSession, page: PageParams
) -> tuple[list[dict], dict]:
    season = await repo.get_active_season(db)
    if season is None:
        meta = build_meta(page.page, page.limit, 0)
        meta["scope"] = "season"
        meta["season"] = None
        return [], meta

    cache_key = f"lb:season:{season.id}:{page.page}:{page.limit}"
    cached = await get_cached(cache_key)
    if cached is not None:
        return cached["data"], cached["meta"]

    rows, total = await _rating_rows(db, None, page)
    entries = _entries(rows, page)
    meta = build_meta(page.page, page.limit, total)
    meta["scope"] = "season"
    meta["season"] = SeasonRead.model_validate(season).model_dump(
        mode="json"
    )

    await set_cached(cache_key, {"data": entries, "meta": meta})
    return entries, meta


async def get_my_leaderboard(
    db: AsyncSession, user_id: UUID
) -> dict:
    global_rating = await rating_service.get_or_create_user_rating(
        db, user_id, None, commit=True
    )
    global_rank = (
        await repo.count_higher_global(db, global_rating.rating) + 1
    )

    season = await repo.get_active_season(db)
    season_rank = global_rank if season is not None else None

    games: list[GameRatingEntry] = []
    for rating, game_type in await repo.list_user_game_ratings(
        db, user_id
    ):
        rank = (
            await repo.count_higher_game(
                db, game_type.id, rating.rating
            )
            + 1
        )
        games.append(
            GameRatingEntry(
                game_code=game_type.code,
                game_name=game_type.name,
                rating=rating.rating,
                rank=rank,
                matches_played=rating.matches_played,
                wins=rating.wins,
                losses=rating.losses,
                draws=rating.draws,
            )
        )

    since = utcnow() - timedelta(days=WEEKLY_WINDOW_DAYS)
    own_delta = await db.scalar(
        select(func.sum(RatingHistory.delta)).where(
            RatingHistory.user_id == user_id,
            RatingHistory.created_at >= since,
            RatingHistory.reason == RatingReason.MATCH.value,
        )
    )
    weekly_delta = int(own_delta or 0)
    weekly_rank: int | None = None
    if own_delta is not None:
        deltas = (
            select(
                RatingHistory.user_id,
                func.sum(RatingHistory.delta).label("delta"),
            )
            .join(User, RatingHistory.user_id == User.id)
            .where(
                RatingHistory.created_at >= since,
                RatingHistory.reason == RatingReason.MATCH.value,
                User.status == AccountStatus.ACTIVE.value,
            )
            .group_by(RatingHistory.user_id)
            .subquery()
        )
        higher = await db.scalar(
            select(func.count())
            .select_from(deltas)
            .where(deltas.c.delta > int(own_delta))
        )
        weekly_rank = int(higher or 0) + 1

    data = MyLeaderboard(
        global_rating=global_rating.rating,
        global_rank=global_rank,
        matches_played=global_rating.matches_played,
        wins=global_rating.wins,
        losses=global_rating.losses,
        draws=global_rating.draws,
        season=(
            SeasonRead.model_validate(season) if season is not None else None
        ),
        season_rank=season_rank,
        weekly_delta=weekly_delta,
        weekly_rank=weekly_rank,
        games=games,
    )
    return data.model_dump(mode="json")
