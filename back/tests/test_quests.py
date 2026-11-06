from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import QuestStatus, WalletTransactionType
from app.modules.economy import repository as economy_repo
from app.modules.economy.models import WalletTransaction, XpAward
from app.modules.profiles import repository as profiles_repo
from app.modules.quests import service as quest_service
from app.modules.quests.models import Quest, UserQuest
from scripts.seed_quests import DEMO_QUESTS, seed_demo_quests
from tests.factories import (
    create_game_type,
    create_quest,
    create_user_quest,
)

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
QUESTS_URL = f"{API}/quests"
PASSWORD = "Password123"


@dataclass
class QuestSetup:
    headers: dict[str, str]
    user_id: UUID
    daily_play: Quest
    daily_score: Quest
    daily_pack: Quest
    weekly_play: Quest
    weekly_win: Quest


async def _register(
    client: AsyncClient,
    email: str = "quests@example.com",
    username: str = "quests_user",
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
) -> QuestSetup:
    headers, user_id = await _register(client)
    daily_play = await create_quest(
        db,
        code="daily_play",
        title="Play 1 game",
        event_type="PLAY_GAME",
        target_value=1,
        reward_coins=50,
        reward_xp=20,
        period="daily",
        sort_order=1,
    )
    daily_score = await create_quest(
        db,
        code="daily_score",
        title="Score 100 points",
        event_type="SCORE_POINTS",
        target_value=100,
        reward_coins=80,
        reward_xp=30,
        period="daily",
        sort_order=2,
    )
    daily_pack = await create_quest(
        db,
        code="daily_pack",
        title="Open 1 pack",
        event_type="OPEN_PACK",
        target_value=1,
        reward_coins=60,
        reward_xp=20,
        period="daily",
        sort_order=3,
    )
    weekly_play = await create_quest(
        db,
        code="weekly_play",
        title="Play 10 games",
        event_type="PLAY_GAME",
        target_value=10,
        reward_coins=500,
        reward_xp=200,
        period="weekly",
        sort_order=1,
    )
    weekly_win = await create_quest(
        db,
        code="weekly_win",
        title="Win 3 PvP matches",
        event_type="WIN_GAME",
        target_value=3,
        reward_coins=600,
        reward_xp=250,
        period="weekly",
        sort_order=2,
    )
    await db.commit()
    return QuestSetup(
        headers=headers,
        user_id=user_id,
        daily_play=daily_play,
        daily_score=daily_score,
        daily_pack=daily_pack,
        weekly_play=weekly_play,
        weekly_win=weekly_win,
    )


async def _daily(client: AsyncClient, headers: dict[str, str]) -> dict:
    response = await client.get(f"{QUESTS_URL}/daily", headers=headers)
    assert response.status_code == 200
    return response.json()


async def _weekly(client: AsyncClient, headers: dict[str, str]) -> dict:
    response = await client.get(f"{QUESTS_URL}/weekly", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_period_keys_and_ends() -> None:
    now = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)

    assert quest_service.period_key("daily", now) == "2026-01-05"
    assert quest_service.period_key("weekly", now) == "2026-W02"
    assert quest_service.period_end("daily", now) == datetime(
        2026, 1, 6, 0, 0, tzinfo=UTC
    )
    assert quest_service.period_end("weekly", now) == datetime(
        2026, 1, 12, 0, 0, tzinfo=UTC
    )


async def test_daily_and_weekly_assignment(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    daily = await _daily(client, setup.headers)
    assert len(daily["data"]) == 3
    assert daily["meta"]["period_key"]
    assert daily["meta"]["period_end"]
    assert all(item["status"] == "AVAILABLE" for item in daily["data"])
    assert all(item["progress"] == 0 for item in daily["data"])

    again = await _daily(client, setup.headers)
    assert len(again["data"]) == 3

    weekly = await _weekly(client, setup.headers)
    assert len(weekly["data"]) == 2

    total = await db_session.scalar(
        select(func.count()).select_from(UserQuest)
    )
    assert total == 5


async def test_progress_claim_and_idempotency(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)
    daily = await _daily(client, setup.headers)
    play = next(
        item for item in daily["data"] if item["code"] == "daily_play"
    )
    score = next(
        item for item in daily["data"] if item["code"] == "daily_score"
    )

    await quest_service.add_progress(
        db_session, setup.user_id, "PLAY_GAME", 1
    )
    await db_session.commit()

    daily = await _daily(client, setup.headers)
    play_after = next(
        item for item in daily["data"] if item["code"] == "daily_play"
    )
    assert play_after["status"] == "COMPLETED"
    assert play_after["progress"] == 1

    weekly = await _weekly(client, setup.headers)
    weekly_play = next(
        item for item in weekly["data"] if item["code"] == "weekly_play"
    )
    assert weekly_play["progress"] == 1
    assert weekly_play["status"] == "IN_PROGRESS"

    claim = await client.post(
        f"{QUESTS_URL}/{play['user_quest_id']}/claim",
        headers=setup.headers,
    )
    assert claim.status_code == 200
    claim_data = claim.json()["data"]
    assert claim_data["coins_earned"] == 50
    assert claim_data["xp_earned"] == 20
    assert claim_data["status"] == "CLAIMED"

    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    profile = await profiles_repo.get_profile(db_session, setup.user_id)
    assert wallet is not None and wallet.balance == settings.starting_coins + 50
    assert profile is not None and profile.xp == 20

    transaction = await db_session.scalar(
        select(WalletTransaction).where(
            WalletTransaction.idempotency_key
            == f"quest:{play['user_quest_id']}"
        )
    )
    assert transaction is not None
    assert transaction.type == WalletTransactionType.DAILY_QUEST_REWARD.value
    assert transaction.amount == 50

    award = await db_session.scalar(
        select(XpAward).where(
            XpAward.idempotency_key == f"quest:{play['user_quest_id']}"
        )
    )
    assert award is not None and award.amount == 20

    repeat = await client.post(
        f"{QUESTS_URL}/{play['user_quest_id']}/claim",
        headers=setup.headers,
    )
    assert repeat.status_code == 409
    assert repeat.json()["error"]["code"] == "QUEST_ALREADY_CLAIMED"

    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    assert wallet is not None and wallet.balance == settings.starting_coins + 50

    not_done = await client.post(
        f"{QUESTS_URL}/{score['user_quest_id']}/claim",
        headers=setup.headers,
    )
    assert not_done.status_code == 409
    assert not_done.json()["error"]["code"] == "QUEST_NOT_COMPLETED"

    history = await client.get(f"{QUESTS_URL}/history", headers=setup.headers)
    assert history.json()["meta"]["total"] == 1
    assert history.json()["data"][0]["code"] == "daily_play"
    assert history.json()["data"][0]["status"] == "CLAIMED"


async def test_score_and_pack_progress(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)
    await _daily(client, setup.headers)

    await quest_service.add_progress(
        db_session, setup.user_id, "SCORE_POINTS", 100
    )
    await quest_service.add_progress(
        db_session, setup.user_id, "OPEN_PACK", 1
    )
    await db_session.commit()

    daily = await _daily(client, setup.headers)
    by_code = {item["code"]: item for item in daily["data"]}
    assert by_code["daily_score"]["status"] == "COMPLETED"
    assert by_code["daily_score"]["progress"] == 100
    assert by_code["daily_pack"]["status"] == "COMPLETED"
    assert by_code["daily_pack"]["progress"] == 1


async def test_game_completion_updates_quests(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)
    await create_game_type(
        db_session,
        code="quest_game",
        name="Quest Game",
        config={
            "time_limit_seconds": 60,
            "max_score": 1000,
            "reward_coins": 0,
            "coins_per_point": 0,
            "reward_xp": 0,
            "xp_per_point": 0,
        },
    )
    await db_session.commit()

    start = await client.post(
        f"{API}/games/quest_game/start", headers=setup.headers
    )
    assert start.status_code == 201
    session_id = start.json()["data"]["session_id"]
    complete = await client.post(
        f"{API}/games/sessions/{session_id}/complete",
        headers=setup.headers,
        json={"score": 100},
    )
    assert complete.status_code == 200

    daily = await _daily(client, setup.headers)
    by_code = {item["code"]: item for item in daily["data"]}
    assert by_code["daily_play"]["status"] == "COMPLETED"
    assert by_code["daily_score"]["status"] == "COMPLETED"
    assert by_code["daily_score"]["progress"] == 100
    assert by_code["daily_pack"]["status"] == "AVAILABLE"

    weekly = await _weekly(client, setup.headers)
    weekly_play = next(
        item for item in weekly["data"] if item["code"] == "weekly_play"
    )
    assert weekly_play["progress"] == 1
    assert weekly_play["status"] == "IN_PROGRESS"


async def test_expire_stale_user_quests(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    completed = await create_user_quest(
        db_session,
        setup.user_id,
        setup.daily_play,
        period_key="2000-01-01",
        progress=1,
        status="COMPLETED",
        completed_at=datetime.now(UTC),
    )
    in_progress = await create_user_quest(
        db_session,
        setup.user_id,
        setup.daily_score,
        period_key="2000-01-01",
        progress=10,
        status="IN_PROGRESS",
    )
    claimed = await create_user_quest(
        db_session,
        setup.user_id,
        setup.daily_pack,
        period_key="2000-01-01",
        progress=1,
        status="CLAIMED",
        claimed_at=datetime.now(UTC),
    )
    old_weekly = await create_user_quest(
        db_session,
        setup.user_id,
        setup.weekly_play,
        period_key="2000-W01",
        progress=10,
        status="COMPLETED",
    )
    await db_session.commit()

    count = await quest_service.expire_stale_user_quests(db_session)

    assert count == 3
    for item in (completed, in_progress, old_weekly):
        await db_session.refresh(item)
        assert item.status == QuestStatus.EXPIRED.value
    await db_session.refresh(claimed)
    assert claimed.status == QuestStatus.CLAIMED.value


async def test_seed_quests_is_idempotent(
    db_session: AsyncSession,
) -> None:
    await seed_demo_quests(db_session)
    first_count = await db_session.scalar(
        select(func.count()).select_from(Quest)
    )
    await seed_demo_quests(db_session)
    second_count = await db_session.scalar(
        select(func.count()).select_from(Quest)
    )

    assert first_count == second_count == len(DEMO_QUESTS)
    codes = set(
        (await db_session.execute(select(Quest.code))).scalars().all()
    )
    assert codes == {spec["code"] for spec in DEMO_QUESTS}
