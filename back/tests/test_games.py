import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import GameSessionStatus, WalletTransactionType
from app.core.database import SessionFactory
from app.modules.economy import repository as economy_repo
from app.modules.economy.models import WalletTransaction, XpAward
from app.modules.games import service as game_service
from app.modules.games.config import GameTypeConfig
from app.modules.games.models import GameResult, GameSession, GameType
from app.modules.games.schemas import GameCompleteRequest
from app.modules.profiles import repository as profiles_repo
from scripts.seed_games import DEMO_GAMES, seed_demo_games
from tests.factories import create_game_session, create_game_type

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
GAMES_URL = f"{API}/games"
PASSWORD = "Password123"

TEST_CONFIG = {
    "time_limit_seconds": 60,
    "max_score": 1000,
    "daily_attempts": 10,
    "reward_coins": 10,
    "coins_per_point": 0.5,
    "max_coins": 100,
    "reward_xp": 5,
    "xp_per_point": 0.2,
    "max_xp": 50,
}


async def _register(
    client: AsyncClient,
    email: str = "games@example.com",
    username: str = "games_user",
) -> tuple[dict[str, str], UUID]:
    response = await client.post(
        REGISTER_URL,
        json={"email": email, "username": username, "password": PASSWORD},
    )
    assert response.status_code == 201
    data = response.json()["data"]
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}
    return headers, UUID(data["user"]["id"])


async def _setup_game(
    client: AsyncClient,
    db: AsyncSession,
    *,
    code: str = "draft",
    config: dict | None = None,
) -> tuple[dict[str, str], UUID, GameType]:
    headers, user_id = await _register(client)
    game_type = await create_game_type(
        db,
        code=code,
        name=code.title(),
        description="Test game",
        config=config or TEST_CONFIG,
    )
    await db.commit()
    return headers, user_id, game_type


async def _start(
    client: AsyncClient, headers: dict[str, str], code: str = "draft"
) -> dict:
    response = await client.post(f"{GAMES_URL}/{code}/start", headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def _complete(
    client: AsyncClient,
    headers: dict[str, str],
    session_id: str,
    score: int,
    result_data: dict | None = None,
):
    return await client.post(
        f"{GAMES_URL}/sessions/{session_id}/complete",
        headers=headers,
        json={"score": score, "result_data": result_data or {}},
    )


def test_calculate_rewards_caps() -> None:
    config = GameTypeConfig.model_validate(TEST_CONFIG)

    coins, xp = game_service.calculate_rewards(config, 1000)
    assert coins == 100
    assert xp == 50

    base_coins, base_xp = game_service.calculate_rewards(config, 0)
    assert base_coins == 10
    assert base_xp == 5


async def test_list_games(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    active = await create_game_type(
        db_session, code="draft", name="Draft", config=TEST_CONFIG
    )
    inactive = await create_game_type(
        db_session,
        code="disabled",
        name="Disabled",
        config=TEST_CONFIG,
        is_active=False,
    )
    await db_session.commit()

    response = await client.get(GAMES_URL)

    assert response.status_code == 200
    codes = {game["code"] for game in response.json()["data"]}
    assert codes == {"draft"}
    assert str(inactive.id) not in {
        game["id"] for game in response.json()["data"]
    }
    assert active.code == "draft"


async def test_start_session(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id, game_type = await _setup_game(client, db_session)
    await create_game_type(
        db_session,
        code="off",
        name="Off",
        config=TEST_CONFIG,
        is_active=False,
    )
    await db_session.commit()

    data = await _start(client, headers)

    assert data["status"] == GameSessionStatus.STARTED.value
    assert data["game"]["code"] == "draft"
    assert data["time_limit_seconds"] == 60
    started_at = datetime.fromisoformat(data["started_at"])
    expires_at = datetime.fromisoformat(data["expires_at"])
    assert expires_at > started_at
    assert (expires_at - started_at).total_seconds() == 60

    session = await db_session.scalar(
        select(GameSession).where(GameSession.id == UUID(data["session_id"]))
    )
    assert session is not None
    assert session.user_id == user_id
    assert session.game_type_id == game_type.id
    assert session.status == GameSessionStatus.STARTED.value

    missing = await client.post(
        f"{GAMES_URL}/missing/start", headers=headers
    )
    assert missing.status_code == 404

    inactive = await client.post(f"{GAMES_URL}/off/start", headers=headers)
    assert inactive.status_code == 404

    unauthenticated = await client.post(f"{GAMES_URL}/draft/start")
    assert unauthenticated.status_code == 401


async def test_daily_attempt_limit(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    config = {**TEST_CONFIG, "daily_attempts": 1}
    headers, _, _ = await _setup_game(
        client, db_session, code="limited", config=config
    )

    first = await client.post(
        f"{GAMES_URL}/limited/start", headers=headers
    )
    assert first.status_code == 201

    # A live match is reused instead of creating a parallel attempt.
    reused = await client.post(
        f"{GAMES_URL}/limited/start", headers=headers
    )
    assert reused.status_code == 201
    assert reused.json()["data"]["session_id"] == first.json()["data"]["session_id"]

    completed = await _complete(
        client, headers, first.json()["data"]["session_id"], 10
    )
    assert completed.status_code == 200, completed.text

    second = await client.post(
        f"{GAMES_URL}/limited/start", headers=headers
    )
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "GAME_LIMIT_REACHED"
    assert second.json()["error"]["details"]["limit"] == 1


async def test_complete_session_and_rewards(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id, _ = await _setup_game(client, db_session)
    started = await _start(client, headers)

    response = await _complete(
        client,
        headers,
        started["session_id"],
        100,
        {"correct": 8},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "COMPLETED"
    assert data["score"] == 100
    assert data["coins_earned"] == 60
    assert data["xp_earned"] == 25
    assert data["duration_seconds"] >= 0
    assert data["result_data"] == {"correct": 8}
    assert data["replayed"] is False

    session = await db_session.scalar(
        select(GameSession).where(
            GameSession.id == UUID(started["session_id"])
        )
    )
    assert session is not None
    assert session.status == GameSessionStatus.COMPLETED.value
    assert session.score == 100
    assert session.completed_at is not None
    assert session.duration_seconds is not None

    result = await db_session.scalar(
        select(GameResult).where(
            GameResult.session_id == UUID(started["session_id"])
        )
    )
    assert result is not None
    assert result.coins_earned == 60
    assert result.xp_earned == 25

    wallet = await economy_repo.get_wallet(db_session, user_id)
    profile = await profiles_repo.get_profile(db_session, user_id)
    assert wallet is not None
    assert profile is not None
    assert wallet.balance == settings.starting_coins + 60
    assert profile.xp == 25
    assert profile.total_games == 1

    transaction = await db_session.scalar(
        select(WalletTransaction).where(
            WalletTransaction.idempotency_key
            == f"game:{started['session_id']}"
        )
    )
    assert transaction is not None
    assert transaction.amount == 60
    assert transaction.type == WalletTransactionType.GAME_REWARD.value

    award = await db_session.scalar(
        select(XpAward).where(
            XpAward.idempotency_key == f"game:{started['session_id']}"
        )
    )
    assert award is not None
    assert award.amount == 25


async def test_complete_is_idempotent(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id, _ = await _setup_game(client, db_session)
    started = await _start(client, headers)

    first = await _complete(
        client, headers, started["session_id"], 100
    )
    second = await _complete(
        client, headers, started["session_id"], 100
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["data"]["replayed"] is False
    assert second.json()["data"]["replayed"] is True
    assert (
        first.json()["data"]["coins_earned"]
        == second.json()["data"]["coins_earned"]
    )

    wallet = await economy_repo.get_wallet(db_session, user_id)
    profile = await profiles_repo.get_profile(db_session, user_id)
    assert wallet is not None
    assert profile is not None
    assert wallet.balance == settings.starting_coins + 60
    assert profile.xp == 25
    assert profile.total_games == 1

    result_count = await db_session.scalar(
        select(func.count())
        .select_from(GameResult)
        .where(GameResult.session_id == UUID(started["session_id"]))
    )
    award_count = await db_session.scalar(
        select(func.count())
        .select_from(XpAward)
        .where(XpAward.user_id == user_id)
    )
    assert result_count == 1
    assert award_count == 1


async def test_complete_foreign_session(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, _ = await _setup_game(client, db_session)
    started = await _start(client, headers)
    other_headers, _ = await _register(
        client, "other-games@example.com", "other_games"
    )

    foreign = await _complete(
        client, other_headers, started["session_id"], 100
    )
    assert foreign.status_code == 404

    owner = await _complete(client, headers, started["session_id"], 100)
    assert owner.status_code == 200


async def test_complete_expired_session(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id, game_type = await _setup_game(client, db_session)
    now = datetime.now(UTC)
    session = await create_game_session(
        db_session,
        user_id,
        game_type,
        started_at=now - timedelta(minutes=10),
        expires_at=now - timedelta(minutes=5),
    )
    await db_session.commit()

    response = await _complete(
        client, headers, str(session.id), 100
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SESSION_EXPIRED"

    await db_session.refresh(session)
    assert session.status == GameSessionStatus.EXPIRED.value
    assert await db_session.scalar(
        select(func.count())
        .select_from(GameResult)
        .where(GameResult.session_id == session.id)
    ) == 0
    wallet = await economy_repo.get_wallet(db_session, user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins


async def test_score_above_maximum(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    config = {**TEST_CONFIG, "max_score": 100}
    headers, user_id, _ = await _setup_game(
        client, db_session, config=config
    )
    started = await _start(client, headers)

    response = await _complete(
        client, headers, started["session_id"], 101
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_SCORE"

    session = await db_session.scalar(
        select(GameSession).where(
            GameSession.id == UUID(started["session_id"])
        )
    )
    assert session is not None
    assert session.status == GameSessionStatus.STARTED.value
    wallet = await economy_repo.get_wallet(db_session, user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins


async def test_zero_reward_completion(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    config = {
        "time_limit_seconds": 60,
        "max_score": 100,
        "reward_coins": 0,
        "coins_per_point": 0,
        "reward_xp": 0,
        "xp_per_point": 0,
    }
    headers, user_id, _ = await _setup_game(
        client, db_session, config=config
    )
    started = await _start(client, headers)

    response = await _complete(
        client, headers, started["session_id"], 50
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["coins_earned"] == 0
    assert data["xp_earned"] == 0

    wallet = await economy_repo.get_wallet(db_session, user_id)
    profile = await profiles_repo.get_profile(db_session, user_id)
    assert wallet is not None
    assert profile is not None
    assert wallet.balance == settings.starting_coins
    assert profile.xp == 0
    assert profile.total_games == 1

    reward_count = await db_session.scalar(
        select(func.count())
        .select_from(WalletTransaction)
        .where(
            WalletTransaction.user_id == user_id,
            WalletTransaction.type == WalletTransactionType.GAME_REWARD.value,
        )
    )
    assert reward_count == 0


async def test_concurrent_complete_applied_once(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id, _ = await _setup_game(client, db_session)
    started = await _start(client, headers)
    payload = GameCompleteRequest(score=100)

    async def do_complete():
        async with SessionFactory() as session:
            return await game_service.complete_session(
                session,
                user_id,
                UUID(started["session_id"]),
                payload,
            )

    first, second = await asyncio.gather(do_complete(), do_complete())

    assert {first.replayed, second.replayed} == {False, True}

    async with SessionFactory() as session:
        wallet = await economy_repo.get_wallet(session, user_id)
        profile = await profiles_repo.get_profile(session, user_id)
        result_count = await session.scalar(
            select(func.count())
            .select_from(GameResult)
            .where(GameResult.session_id == UUID(started["session_id"]))
        )
        assert wallet is not None
        assert profile is not None
        assert wallet.balance == settings.starting_coins + 60
        assert profile.xp == 25
        assert profile.total_games == 1
        assert result_count == 1


async def test_expire_stale_sessions(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, user_id, game_type = await _setup_game(client, db_session)
    now = datetime.now(UTC)
    stale = await create_game_session(
        db_session,
        user_id,
        game_type,
        started_at=now - timedelta(minutes=10),
        expires_at=now - timedelta(minutes=5),
    )
    fresh = await create_game_session(
        db_session,
        user_id,
        game_type,
        started_at=now,
        expires_at=now + timedelta(minutes=5),
    )
    await db_session.commit()

    count = await game_service.expire_stale_sessions(db_session)

    assert count == 1
    await db_session.refresh(stale)
    await db_session.refresh(fresh)
    assert stale.status == GameSessionStatus.EXPIRED.value
    assert fresh.status == GameSessionStatus.STARTED.value


async def test_seed_games_is_idempotent(
    db_session: AsyncSession,
) -> None:
    await seed_demo_games(db_session)
    first_count = await db_session.scalar(
        select(func.count()).select_from(GameType)
    )

    await seed_demo_games(db_session)
    second_count = await db_session.scalar(
        select(func.count()).select_from(GameType)
    )

    assert first_count == second_count == len(DEMO_GAMES)
    codes = set(
        (
            await db_session.execute(select(GameType.code))
        )
        .scalars()
        .all()
    )
    assert codes == {spec["code"] for spec in DEMO_GAMES}


async def test_server_match_history_and_game_statistics(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id, _ = await _setup_game(
        client, db_session, code="history_game"
    )
    session = await _start(client, headers, "history_game")
    completed = await _complete(
        client, headers, session["session_id"], 120
    )
    assert completed.status_code == 200

    history = await client.get(
        f"{GAMES_URL}/history", headers=headers
    )
    assert history.status_code == 200
    body = history.json()
    assert body["meta"]["total"] == 1
    item = body["data"][0]
    assert item["source"] == "solo"
    assert item["game_code"] == "history_game"
    assert item["score"] == 120
    assert item["coins_earned"] > 0

    pvp_only = await client.get(
        f"{GAMES_URL}/history", headers=headers, params={"source": "pvp"}
    )
    assert pvp_only.json()["meta"]["total"] == 0

    statistics = await client.get(
        f"{API}/users/{user_id}/statistics"
    )
    games = statistics.json()["data"]["games"]
    game_stats = next(
        item for item in games if item["game_code"] == "history_game"
    )
    assert game_stats["games_played"] == 1
    assert game_stats["best_score"] == 120
    assert game_stats["average_score"] == 120.0
