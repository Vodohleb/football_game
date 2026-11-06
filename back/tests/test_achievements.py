from dataclasses import dataclass
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import WalletTransactionType
from app.modules.achievements.models import Achievement, UserAchievement
from app.modules.economy import repository as economy_repo
from app.modules.economy.models import WalletTransaction, XpAward
from app.modules.profiles import repository as profiles_repo
from scripts.seed_achievements import (
    DEMO_ACHIEVEMENTS,
    seed_demo_achievements,
)
from tests.factories import (
    create_achievement,
    create_game_type,
    create_pack,
    create_pack_opening,
)

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
PASSWORD = "Password123"


@dataclass
class AchievementSetup:
    headers: dict[str, str]
    user_id: UUID
    first: Achievement
    score: Achievement
    pack: Achievement


async def _register(
    client: AsyncClient,
    email: str = "achievements@example.com",
    username: str = "achievements_user",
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
) -> AchievementSetup:
    headers, user_id = await _register(client)
    first = await create_achievement(
        db,
        code="first_game",
        title="First Kick",
        condition_type="GAMES_PLAYED",
        condition_value=1,
        reward_coins=100,
        reward_xp=50,
    )
    score = await create_achievement(
        db,
        code="score_100",
        title="Century",
        condition_type="SCORE_POINTS",
        condition_value=100,
        reward_coins=50,
        reward_xp=20,
    )
    pack = await create_achievement(
        db,
        code="packs_1",
        title="First Pack",
        condition_type="PACKS_OPENED",
        condition_value=1,
        reward_coins=30,
        reward_xp=10,
    )
    await db.commit()
    return AchievementSetup(
        headers=headers,
        user_id=user_id,
        first=first,
        score=score,
        pack=pack,
    )


async def test_achievement_definitions_and_empty_user_list(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    definitions = await client.get(f"{API}/achievements")
    assert definitions.status_code == 200
    codes = {item["code"] for item in definitions.json()["data"]}
    assert codes == {"first_game", "score_100", "packs_1"}

    mine = await client.get(
        f"{API}/users/me/achievements", headers=setup.headers
    )
    assert mine.status_code == 200
    assert mine.json()["data"] == []

    public = await client.get(
        f"{API}/users/{setup.user_id}/achievements"
    )
    assert public.status_code == 200
    assert public.json()["data"] == []

    unauthenticated = await client.get(
        f"{API}/users/me/achievements"
    )
    assert unauthenticated.status_code == 401


async def test_game_unlocks_achievements_and_rewards_once(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)
    await create_game_type(
        db_session,
        code="achievement_game",
        name="Achievement Game",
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
        f"{API}/games/achievement_game/start", headers=setup.headers
    )
    session_id = start.json()["data"]["session_id"]
    complete = await client.post(
        f"{API}/games/sessions/{session_id}/complete",
        headers=setup.headers,
        json={"score": 100},
    )
    assert complete.status_code == 200

    mine = await client.get(
        f"{API}/users/me/achievements", headers=setup.headers
    )
    unlocked = {item["code"] for item in mine.json()["data"]}
    assert unlocked == {"first_game", "score_100"}

    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    profile = await profiles_repo.get_profile(db_session, setup.user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 150
    assert profile is not None
    assert profile.xp == 70

    reward_transactions = await db_session.scalar(
        select(func.count())
        .select_from(WalletTransaction)
        .where(
            WalletTransaction.user_id == setup.user_id,
            WalletTransaction.type
            == WalletTransactionType.ACHIEVEMENT_REWARD.value,
        )
    )
    xp_awards = await db_session.scalar(
        select(func.count())
        .select_from(XpAward)
        .where(XpAward.user_id == setup.user_id)
    )
    assert reward_transactions == 2
    assert xp_awards == 2

    again = await client.get(
        f"{API}/users/me/achievements", headers=setup.headers
    )
    assert again.status_code == 200
    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 150

    count = await db_session.scalar(
        select(func.count())
        .select_from(UserAchievement)
        .where(UserAchievement.user_id == setup.user_id)
    )
    assert count == 2

    public = await client.get(
        f"{API}/users/{setup.user_id}/achievements"
    )
    assert len(public.json()["data"]) == 2
    assert "email" not in public.json()["data"][0]

    statistics = await client.get(
        f"{API}/users/{setup.user_id}/statistics"
    )
    assert len(statistics.json()["data"]["achievements"]) == 2


async def test_pack_metric_unlocks_achievement(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id = await _register(
        client, "packs-achievement@example.com", "packs_achievement"
    )
    await create_achievement(
        db_session,
        code="packs_1",
        title="First Pack",
        condition_type="PACKS_OPENED",
        condition_value=1,
        reward_coins=30,
        reward_xp=10,
    )
    await create_achievement(
        db_session,
        code="games_10",
        title="Regular Starter",
        condition_type="GAMES_PLAYED",
        condition_value=10,
        reward_coins=0,
        reward_xp=0,
    )
    pack = await create_pack(
        db_session, code="achievement-pack", name="Achievement Pack"
    )
    await create_pack_opening(db_session, user_id, pack)
    await db_session.commit()

    mine = await client.get(
        f"{API}/users/me/achievements", headers=headers
    )

    assert mine.status_code == 200
    assert [item["code"] for item in mine.json()["data"]] == ["packs_1"]

    wallet = await economy_repo.get_wallet(db_session, user_id)
    profile = await profiles_repo.get_profile(db_session, user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 30
    assert profile is not None
    assert profile.xp == 10

    again = await client.get(
        f"{API}/users/me/achievements", headers=headers
    )
    assert again.status_code == 200
    wallet = await economy_repo.get_wallet(db_session, user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 30

    progress = await client.get(
        f"{API}/users/me/achievements/progress", headers=headers
    )
    assert progress.status_code == 200
    progress_by_code = {
        item["code"]: item for item in progress.json()["data"]
    }
    assert progress_by_code["packs_1"]["current_value"] == 1
    assert progress_by_code["packs_1"]["target_value"] == 1
    assert progress_by_code["packs_1"]["progress_percent"] == 100.0
    assert progress_by_code["packs_1"]["unlocked"] is True
    assert progress_by_code["packs_1"]["unlocked_at"] is not None
    assert progress_by_code["games_10"]["current_value"] == 0
    assert progress_by_code["games_10"]["target_value"] == 10
    assert progress_by_code["games_10"]["progress_percent"] == 0.0
    assert progress_by_code["games_10"]["unlocked"] is False


async def test_seed_achievements_is_idempotent(
    db_session: AsyncSession,
) -> None:
    await seed_demo_achievements(db_session)
    first_count = await db_session.scalar(
        select(func.count()).select_from(Achievement)
    )
    await seed_demo_achievements(db_session)
    second_count = await db_session.scalar(
        select(func.count()).select_from(Achievement)
    )

    assert first_count == second_count == len(DEMO_ACHIEVEMENTS)
