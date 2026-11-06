from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import RatingReason
from app.core.exceptions import BadRequestError, NotFoundError
from app.modules.games.models import GameType
from app.modules.ratings import repository as repo
from app.modules.ratings.models import RatingHistory, Season, UserRating
from app.services.leaderboard_cache import invalidate_leaderboards
from app.utils.time import utcnow


@dataclass(frozen=True, slots=True)
class RatingResult:
    user_id: UUID
    score: float


@dataclass(slots=True)
class RatingUpdate:
    user_id: UUID
    game_type_id: UUID
    rating_before: int
    rating_after: int
    delta: int


def expected_score(rating: int, opponent_rating: float) -> float:
    return 1.0 / (1.0 + 10 ** ((opponent_rating - rating) / 400))


def updated_rating(
    rating: int,
    opponent_rating: float,
    score: float,
    k_factor: int | None = None,
) -> int:
    k = settings.elo_k_factor if k_factor is None else k_factor
    new_rating = rating + k * (score - expected_score(rating, opponent_rating))
    return max(0, round(new_rating))


def weighted_global_rating(
    entries: list[tuple[int, int]], default_rating: int = 1000
) -> int:
    if not entries:
        return default_rating
    total_weight = sum(max(matches, 1) for _, matches in entries)
    weighted = sum(
        rating * max(matches, 1) for rating, matches in entries
    )
    if total_weight <= 0:
        return default_rating
    return round(weighted / total_weight)


async def _get_or_create_rating(
    db: AsyncSession,
    user_id: UUID,
    game_type_id: UUID | None,
) -> UserRating:
    rating = await repo.get_user_rating_for_update(
        db, user_id, game_type_id
    )
    if rating is None:
        rating = UserRating(
            user_id=user_id,
            game_type_id=game_type_id,
            rating=settings.default_rating,
        )
        db.add(rating)
        await db.flush()
    return rating


async def get_or_create_user_rating(
    db: AsyncSession,
    user_id: UUID,
    game_type_id: UUID | None = None,
    *,
    commit: bool = False,
) -> UserRating:
    rating = await _get_or_create_rating(db, user_id, game_type_id)
    if commit:
        await db.commit()
        await db.refresh(rating)
    return rating


async def _recompute_global_rating(
    db: AsyncSession, user_id: UUID
) -> UserRating:
    rows = (
        (
            await db.execute(
                select(UserRating).where(
                    UserRating.user_id == user_id,
                    UserRating.game_type_id.is_not(None),
                )
            )
        )
        .scalars()
        .all()
    )

    global_rating = await _get_or_create_rating(db, user_id, None)
    global_rating.rating = weighted_global_rating(
        [(row.rating, row.matches_played) for row in rows],
        settings.default_rating,
    )
    global_rating.matches_played = sum(row.matches_played for row in rows)
    global_rating.wins = sum(row.wins for row in rows)
    global_rating.losses = sum(row.losses for row in rows)
    global_rating.draws = sum(row.draws for row in rows)
    return global_rating


async def apply_match_ratings(
    db: AsyncSession,
    *,
    game_type_code: str,
    results: list[RatingResult],
    reference_id: UUID | None,
    idempotency_key: str,
    commit: bool = True,
) -> list[RatingUpdate]:
    if len(results) < 2:
        raise BadRequestError(
            "At least two players are required", code="INVALID_RESULTS"
        )

    user_ids = [result.user_id for result in results]
    if len(set(user_ids)) != len(user_ids):
        raise BadRequestError(
            "Duplicate players in match results", code="INVALID_RESULTS"
        )
    if any(float(result.score) not in (0.0, 0.5, 1.0) for result in results):
        raise BadRequestError(
            "Each score must be 0, 0.5 or 1", code="INVALID_RESULTS"
        )
    if not idempotency_key:
        raise BadRequestError(
            "Idempotency key is required", code="INVALID_IDEMPOTENCY_KEY"
        )

    existing = await db.scalar(
        select(func.count())
        .select_from(RatingHistory)
        .where(RatingHistory.idempotency_key == idempotency_key)
    )
    if existing:
        return []

    game_type = await db.scalar(
        select(GameType).where(
            GameType.code == game_type_code,
            GameType.is_active.is_(True),
        )
    )
    if game_type is None:
        raise NotFoundError("Game not found")

    season = await repo.get_active_season(db)

    game_ratings: dict[UUID, UserRating] = {}
    for result in sorted(results, key=lambda item: str(item.user_id)):
        game_ratings[result.user_id] = await _get_or_create_rating(
            db, result.user_id, game_type.id
        )

    before_ratings = {
        user_id: rating.rating for user_id, rating in game_ratings.items()
    }

    updates: list[RatingUpdate] = []
    for result in results:
        own = game_ratings[result.user_id]
        opponents = [
            before_ratings[other.user_id]
            for other in results
            if other.user_id != result.user_id
        ]
        opponent_average = sum(opponents) / len(opponents)
        before = before_ratings[result.user_id]
        after = updated_rating(
            before,
            opponent_average,
            float(result.score),
            settings.elo_k_factor,
        )

        own.rating = after
        own.matches_played += 1
        if float(result.score) == 1.0:
            own.wins += 1
        elif float(result.score) == 0.0:
            own.losses += 1
        else:
            own.draws += 1

        db.add(
            RatingHistory(
                user_id=result.user_id,
                game_type_id=game_type.id,
                season_id=season.id if season else None,
                rating_before=before,
                rating_after=after,
                delta=after - before,
                reason=RatingReason.MATCH.value,
                reference_id=reference_id,
                idempotency_key=idempotency_key,
            )
        )
        updates.append(
            RatingUpdate(
                user_id=result.user_id,
                game_type_id=game_type.id,
                rating_before=before,
                rating_after=after,
                delta=after - before,
            )
        )

    for result in results:
        await _recompute_global_rating(db, result.user_id)

    await db.flush()
    await invalidate_leaderboards()
    if commit:
        await db.commit()

    return updates


async def start_new_season(
    db: AsyncSession,
    *,
    code: str,
    name: str,
    starts_at: datetime,
    ends_at: datetime,
    commit: bool = True,
) -> tuple[Season, int]:
    current = await repo.get_active_season(db)
    if current is not None:
        await repo.deactivate_active_seasons(db)

    season = Season(
        code=code,
        name=name,
        starts_at=starts_at,
        ends_at=ends_at,
        is_active=True,
    )
    db.add(season)
    await db.flush()

    rows = (
        (await db.execute(select(UserRating).with_for_update()))
        .scalars()
        .all()
    )

    reset_count = 0
    for row in rows:
        if (
            row.rating != settings.default_rating
            or row.matches_played
            or row.wins
            or row.losses
            or row.draws
        ):
            db.add(
                RatingHistory(
                    user_id=row.user_id,
                    game_type_id=row.game_type_id,
                    season_id=current.id if current else None,
                    rating_before=row.rating,
                    rating_after=settings.default_rating,
                    delta=settings.default_rating - row.rating,
                    reason=RatingReason.SEASON_RESET.value,
                    idempotency_key=f"season-reset:{season.id}:{row.id}",
                )
            )
        row.rating = settings.default_rating
        row.matches_played = 0
        row.wins = 0
        row.losses = 0
        row.draws = 0
        reset_count += 1

    await db.flush()
    await invalidate_leaderboards()
    if commit:
        await db.commit()

    return season, reset_count


async def ensure_active_season(
    db: AsyncSession, *, commit: bool = True
) -> Season:
    current = await repo.get_active_season(db)
    if current is not None:
        return current

    now = utcnow()
    year = now.year
    code = f"season-{year}"
    existing = await db.scalar(select(Season).where(Season.code == code))
    if existing is not None:
        existing.is_active = True
        season = existing
    else:
        season = Season(
            code=code,
            name=f"Season {year}",
            starts_at=datetime(year, 1, 1, tzinfo=UTC),
            ends_at=datetime(year, 12, 31, 23, 59, 59, tzinfo=UTC),
            is_active=True,
        )
        db.add(season)

    await db.flush()
    if commit:
        await db.commit()

    return season
