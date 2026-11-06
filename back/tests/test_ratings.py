from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.redis import redis_client
from app.modules.games.models import GameType
from app.modules.ratings import repository as ratings_repo
from app.modules.ratings.models import RatingHistory, Season, UserRating
from app.services import rating_service
from tests.factories import create_game_type, create_season

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
LEADERBOARD_URL = f"{API}/leaderboard"
PASSWORD = "Password123"


async def _register(
    client: AsyncClient,
    email: str,
    username: str,
) -> tuple[dict[str, str], UUID]:
    response = await client.post(
        REGISTER_URL,
        json={"email": email, "username": username, "password": PASSWORD},
    )
    assert response.status_code == 201
    data = response.json()["data"]
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}
    return headers, UUID(data["user"]["id"])


async def _setup(
    client: AsyncClient, db: AsyncSession
) -> tuple[dict, dict, dict, GameType, Season]:
    headers_a, id_a = await _register(
        client, "rating-a@example.com", "rating_a"
    )
    headers_b, id_b = await _register(
        client, "rating-b@example.com", "rating_b"
    )
    headers_c, id_c = await _register(
        client, "rating-c@example.com", "rating_c"
    )
    game = await create_game_type(
        db, code="penalty", name="Penalty", config={}
    )
    season = await create_season(db, code="season-test")
    await db.commit()
    return (
        {"headers": headers_a, "user_id": id_a},
        {"headers": headers_b, "user_id": id_b},
        {"headers": headers_c, "user_id": id_c},
        game,
        season,
    )


async def _apply(
    db: AsyncSession,
    game_code: str,
    winner_id: UUID,
    loser_id: UUID,
    key: str,
):
    return await rating_service.apply_match_ratings(
        db,
        game_type_code=game_code,
        results=[
            rating_service.RatingResult(winner_id, 1.0),
            rating_service.RatingResult(loser_id, 0.0),
        ],
        reference_id=uuid4(),
        idempotency_key=key,
    )


def test_expected_score_and_updated_rating() -> None:
    assert rating_service.expected_score(1000, 1000) == 0.5
    assert rating_service.updated_rating(1000, 1000, 1.0, 32) == 1016
    assert rating_service.updated_rating(1000, 1000, 0.0, 32) == 984
    assert rating_service.updated_rating(1000, 1000, 0.5, 32) == 1000
    assert rating_service.expected_score(1200, 1000) > 0.5


def test_weighted_global_rating() -> None:
    assert (
        rating_service.weighted_global_rating(
            [(1200, 10), (1000, 0)], default_rating=1000
        )
        == 1182
    )
    assert (
        rating_service.weighted_global_rating([], default_rating=1000)
        == 1000
    )


async def test_match_ratings_and_idempotency(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    player_a, player_b, _, game, _ = await _setup(client, db_session)

    updates = await _apply(
        db_session,
        game.code,
        player_a["user_id"],
        player_b["user_id"],
        "match-1",
    )

    assert sorted(update.delta for update in updates) == [-16, 16]

    rating_a = await ratings_repo.get_user_rating(
        db_session, player_a["user_id"], game.id
    )
    rating_b = await ratings_repo.get_user_rating(
        db_session, player_b["user_id"], game.id
    )
    global_a = await ratings_repo.get_user_rating(
        db_session, player_a["user_id"], None
    )
    global_b = await ratings_repo.get_user_rating(
        db_session, player_b["user_id"], None
    )
    assert rating_a is not None and rating_a.rating == 1016
    assert rating_b is not None and rating_b.rating == 984
    assert global_a is not None and global_a.rating == 1016
    assert global_b is not None and global_b.rating == 984
    assert global_a.matches_played == 1
    assert global_a.wins == 1
    assert global_b.losses == 1

    history_count = await db_session.scalar(
        select(func.count())
        .select_from(RatingHistory)
        .where(RatingHistory.idempotency_key == "match-1")
    )
    assert history_count == 2

    repeated = await _apply(
        db_session,
        game.code,
        player_a["user_id"],
        player_b["user_id"],
        "match-1",
    )
    assert repeated == []

    rating_a = await ratings_repo.get_user_rating(
        db_session, player_a["user_id"], game.id
    )
    assert rating_a is not None and rating_a.rating == 1016


async def test_leaderboards_and_cache(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    player_a, player_b, _, game, _ = await _setup(client, db_session)
    await _apply(
        db_session,
        game.code,
        player_a["user_id"],
        player_b["user_id"],
        "match-1",
    )

    global_board = await client.get(
        f"{LEADERBOARD_URL}/global", params={"limit": 2}
    )
    body = global_board.json()
    assert global_board.status_code == 200
    assert body["meta"]["total"] == 3
    assert body["meta"]["scope"] == "global"
    assert body["data"][0]["username"] == "rating_a"
    assert body["data"][0]["rating"] == 1016
    assert body["data"][0]["rank"] == 1
    assert "email" not in body["data"][0]
    assert body["data"][0]["user_id"] == str(player_a["user_id"])

    cached = await redis_client.get("lb:global:1:2")
    assert cached is not None

    game_board = await client.get(f"{LEADERBOARD_URL}/game/penalty")
    assert game_board.status_code == 200
    assert game_board.json()["meta"]["total"] == 2
    assert game_board.json()["data"][0]["rating"] == 1016

    weekly = await client.get(f"{LEADERBOARD_URL}/weekly")
    weekly_body = weekly.json()
    assert weekly_body["meta"]["total"] == 2
    assert weekly_body["data"][0]["username"] == "rating_a"
    assert weekly_body["data"][0]["user_id"] == str(
        player_a["user_id"]
    )
    assert "avatar_url" in weekly_body["data"][0]
    assert global_board.json()["data"][0]["user_id"] == str(
        player_a["user_id"]
    )
    assert weekly_body["data"][0]["rating_delta"] == 16
    assert weekly_body["data"][1]["rating_delta"] == -16

    season = await client.get(f"{LEADERBOARD_URL}/season")
    assert season.status_code == 200
    assert season.json()["meta"]["season"]["code"] == "season-test"

    me = await client.get(
        f"{LEADERBOARD_URL}/me", headers=player_a["headers"]
    )
    me_data = me.json()["data"]
    assert me_data["global_rank"] == 1
    assert me_data["season_rank"] == 1
    assert me_data["weekly_delta"] == 16
    assert me_data["weekly_rank"] == 1
    assert len(me_data["games"]) == 1
    assert me_data["games"][0]["rating"] == 1016
    assert me_data["games"][0]["game_code"] == "penalty"

    unauthenticated = await client.get(f"{LEADERBOARD_URL}/me")
    assert unauthenticated.status_code == 401

    missing = await client.get(f"{LEADERBOARD_URL}/game/missing")
    assert missing.status_code == 404

    await _apply(
        db_session,
        game.code,
        player_a["user_id"],
        player_b["user_id"],
        "match-2",
    )
    assert await redis_client.get("lb:global:1:2") is None


async def test_season_reset_preserves_history(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    player_a, player_b, player_c, game, old_season = await _setup(
        client, db_session
    )
    await _apply(
        db_session,
        game.code,
        player_a["user_id"],
        player_b["user_id"],
        "match-1",
    )

    now = datetime.now(UTC)
    new_season, reset_count = await rating_service.start_new_season(
        db_session,
        code="season-next",
        name="Next Season",
        starts_at=now,
        ends_at=now + timedelta(days=365),
    )

    assert reset_count == 5
    assert new_season.is_active is True

    ratings = (
        (await db_session.execute(select(UserRating))).scalars().all()
    )
    assert all(rating.rating == settings.default_rating for rating in ratings)
    assert all(
        rating.matches_played == 0
        and rating.wins == 0
        and rating.losses == 0
        and rating.draws == 0
        for rating in ratings
    )

    history_count = await db_session.scalar(
        select(func.count()).select_from(RatingHistory)
    )
    reset_history_count = await db_session.scalar(
        select(func.count())
        .select_from(RatingHistory)
        .where(RatingHistory.reason == "SEASON_RESET")
    )
    assert history_count == 6
    assert reset_history_count == 4

    old = await db_session.scalar(
        select(Season).where(Season.id == old_season.id)
    )
    assert old is not None
    assert old.is_active is False

    global_board = await client.get(f"{LEADERBOARD_URL}/global")
    assert global_board.json()["meta"]["total"] == 3
    assert all(
        entry["rating"] == settings.default_rating
        for entry in global_board.json()["data"]
    )

    weekly = await client.get(f"{LEADERBOARD_URL}/weekly")
    assert weekly.json()["data"][0]["rating_delta"] == 16
    assert weekly.json()["data"][1]["rating_delta"] == -16

    season_board = await client.get(f"{LEADERBOARD_URL}/season")
    assert season_board.json()["meta"]["season"]["code"] == "season-next"

    player_c_rating = await ratings_repo.get_user_rating(
        db_session, player_c["user_id"], None
    )
    assert player_c_rating is not None
    assert player_c_rating.rating == settings.default_rating


async def test_profile_includes_rating(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    player_a, player_b, _, game, _ = await _setup(client, db_session)

    public = await client.get(f"{API}/users/{player_a['user_id']}/profile")
    assert public.json()["data"]["overall_rating"] == settings.default_rating

    await _apply(
        db_session,
        game.code,
        player_a["user_id"],
        player_b["user_id"],
        "match-profile",
    )

    public = await client.get(f"{API}/users/{player_a['user_id']}/profile")
    assert public.json()["data"]["overall_rating"] == 1016

    statistics = await client.get(
        f"{API}/users/{player_a['user_id']}/statistics"
    )
    stats_data = statistics.json()["data"]
    assert stats_data["overall_rating"] == 1016
    assert len(stats_data["games"]) == 1
    assert stats_data["games"][0]["game_code"] == "penalty"
    assert stats_data["games"][0]["rating"] == 1016
    assert stats_data["games"][0]["wins"] == 1


async def test_ensure_active_season_idempotent(
    db_session: AsyncSession,
) -> None:
    first = await rating_service.ensure_active_season(db_session)
    second = await rating_service.ensure_active_season(db_session)

    assert first.id == second.id
    active_count = await db_session.scalar(
        select(func.count())
        .select_from(Season)
        .where(Season.is_active.is_(True))
    )
    assert active_count == 1
