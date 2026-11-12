from dataclasses import dataclass
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import UserRole
from app.modules.admin.models import AntiCheatEvent, AuditLog
from app.modules.economy import repository as economy_repo
from app.modules.users.models import User
from scripts.seed_admin import seed_admin
from tests.factories import create_game_type

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
ADMIN_URL = f"{API}/admin"
PASSWORD = "Password123"


@dataclass
class AdminSetup:
    admin_headers: dict[str, str]
    super_headers: dict[str, str]
    user_headers: dict[str, str]
    admin_id: UUID
    super_id: UUID
    user_id: UUID


async def _register(
    client: AsyncClient, email: str, username: str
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
) -> AdminSetup:
    admin_headers, admin_id = await _register(
        client, "admin@example.com", "admin_user"
    )
    super_headers, super_id = await _register(
        client, "super@example.com", "super_user"
    )
    user_headers, user_id = await _register(
        client, "player@example.com", "player_user"
    )

    admin = await db.get(User, admin_id)
    superadmin = await db.get(User, super_id)
    assert admin is not None and superadmin is not None
    admin.role = UserRole.ADMIN.value
    superadmin.role = UserRole.SUPERADMIN.value
    await db.commit()

    return AdminSetup(
        admin_headers=admin_headers,
        super_headers=super_headers,
        user_headers=user_headers,
        admin_id=admin_id,
        super_id=super_id,
        user_id=user_id,
    )


async def test_admin_rbac_and_user_update(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    unauthenticated = await client.get(f"{ADMIN_URL}/users")
    assert unauthenticated.status_code == 401

    forbidden = await client.get(
        f"{ADMIN_URL}/users", headers=setup.user_headers
    )
    assert forbidden.status_code == 403

    listed = await client.get(
        f"{ADMIN_URL}/users", headers=setup.admin_headers
    )
    assert listed.status_code == 200
    assert listed.json()["meta"]["total"] == 3

    blocked = await client.patch(
        f"{ADMIN_URL}/users/{setup.user_id}",
        headers=setup.admin_headers,
        json={"status": "blocked"},
    )
    assert blocked.status_code == 200
    assert blocked.json()["data"]["status"] == "blocked"

    audit = await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.action == "USER_UPDATE")
    )
    assert audit == 1

    role_denied = await client.patch(
        f"{ADMIN_URL}/users/{setup.user_id}",
        headers=setup.admin_headers,
        json={"role": "admin"},
    )
    assert role_denied.status_code == 403

    role_changed = await client.patch(
        f"{ADMIN_URL}/users/{setup.user_id}",
        headers=setup.super_headers,
        json={"role": "admin"},
    )
    assert role_changed.status_code == 200
    assert role_changed.json()["data"]["role"] == "admin"

    self_block = await client.patch(
        f"{ADMIN_URL}/users/{setup.admin_id}",
        headers=setup.admin_headers,
        json={"status": "blocked"},
    )
    assert self_block.status_code == 400


async def test_admin_economy_and_transactions(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    credit = await client.post(
        f"{ADMIN_URL}/economy/adjust",
        headers=setup.admin_headers,
        json={
            "user_id": str(setup.user_id),
            "amount": 500,
            "reason": "Compensation",
            "idempotency_key": "admin-credit-1",
        },
    )
    assert credit.status_code == 200
    assert credit.json()["data"]["balance_after"] == settings.starting_coins + 500

    debit = await client.post(
        f"{ADMIN_URL}/economy/adjust",
        headers=setup.admin_headers,
        json={
            "user_id": str(setup.user_id),
            "amount": -200,
            "reason": "Correction",
        },
    )
    assert debit.status_code == 200
    assert debit.json()["data"]["balance_after"] == settings.starting_coins + 300

    insufficient = await client.post(
        f"{ADMIN_URL}/economy/adjust",
        headers=setup.admin_headers,
        json={
            "user_id": str(setup.user_id),
            "amount": -999999,
            "reason": "Too much",
        },
    )
    assert insufficient.status_code == 409
    assert insufficient.json()["error"]["code"] == "INSUFFICIENT_BALANCE"

    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 300

    transactions = await client.get(
        f"{ADMIN_URL}/economy/transactions",
        headers=setup.admin_headers,
        params={"user_id": str(setup.user_id)},
    )
    assert transactions.status_code == 200
    assert transactions.json()["meta"]["total"] == 3

    adjustments = await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.action == "ECONOMY_ADJUST")
    )
    assert adjustments == 2


async def test_admin_anti_cheat_and_analytics(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)
    await create_game_type(
        db_session,
        code="admin_game",
        name="Admin Game",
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
        f"{API}/games/admin_game/start", headers=setup.user_headers
    )
    session_id = start.json()["data"]["session_id"]
    complete = await client.post(
        f"{API}/games/sessions/{session_id}/complete",
        headers=setup.user_headers,
        json={"score": 100},
    )
    assert complete.status_code == 200

    events = await client.get(
        f"{ADMIN_URL}/anti-cheat/events",
        headers=setup.admin_headers,
    )
    assert events.status_code == 200
    assert events.json()["meta"]["total"] == 1
    event = events.json()["data"][0]
    assert event["event_type"] == "FAST_GAME_COMPLETION"
    assert event["details"]["game_code"] == "admin_game"

    count = await db_session.scalar(
        select(func.count()).select_from(AntiCheatEvent)
    )
    assert count == 1

    analytics = await client.get(
        f"{ADMIN_URL}/analytics/overview",
        headers=setup.admin_headers,
    )
    data = analytics.json()["data"]
    assert analytics.status_code == 200
    assert data["users_total"] == 3
    assert data["games_completed"] == 1
    assert data["anti_cheat_events_total"] == 1
    assert data["coins_total"] == settings.starting_coins * 3


async def test_admin_content_management(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)
    await create_game_type(
        db_session, code="admin_question_game", name="Question Game"
    )
    await db_session.commit()

    player = await client.post(
        f"{ADMIN_URL}/players",
        headers=setup.admin_headers,
        json={
            "external_id": "admin-player-1",
            "full_name": "Admin Player",
            "short_name": "A. Player",
            "nationality": "Testland",
            "primary_position": "ST",
            "secondary_positions": ["CF"],
            "current_club": "Admin Club",
            "league": "Admin League",
        },
    )
    assert player.status_code == 201
    player_id = player.json()["data"]["id"]

    updated_player = await client.patch(
        f"{ADMIN_URL}/players/{player_id}",
        headers=setup.admin_headers,
        json={"is_active": False},
    )
    assert updated_player.status_code == 200
    assert updated_player.json()["data"]["is_active"] is False

    card = await client.post(
        f"{ADMIN_URL}/cards",
        headers=setup.admin_headers,
        json={
            "player_id": player_id,
            "card_name": "Admin Card",
            "rarity": "rare",
            "overall_rating": 80,
            "pace": 80,
            "shooting": 80,
            "passing": 80,
            "dribbling": 80,
            "defending": 80,
            "physical": 80,
        },
    )
    assert card.status_code == 201
    card_id = card.json()["data"]["id"]

    updated_card = await client.patch(
        f"{ADMIN_URL}/cards/{card_id}",
        headers=setup.admin_headers,
        json={"overall_rating": 85},
    )
    assert updated_card.status_code == 200
    assert updated_card.json()["data"]["overall_rating"] == 85

    pack = await client.post(
        f"{ADMIN_URL}/packs",
        headers=setup.admin_headers,
        json={
            "code": "admin-pack",
            "name": "Admin Pack",
            "price": 100,
            "cards_count": 1,
        },
    )
    assert pack.status_code == 201
    pack_id = pack.json()["data"]["id"]

    probabilities = [
        {
            "rarity": "common",
            "probability": 50,
            "guaranteed": False,
        },
        {
            "rarity": "rare",
            "probability": 50,
            "guaranteed": True,
        },
    ]
    replaced = await client.put(
        f"{ADMIN_URL}/packs/{pack_id}/probabilities",
        headers=setup.admin_headers,
        json=probabilities,
    )
    assert replaced.status_code == 200
    assert len(replaced.json()["data"]["probabilities"]) == 2

    invalid = await client.put(
        f"{ADMIN_URL}/packs/{pack_id}/probabilities",
        headers=setup.admin_headers,
        json=[
            {
                "rarity": "common",
                "probability": 90,
                "guaranteed": False,
            }
        ],
    )
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "INVALID_PROBABILITIES"

    question = await client.post(
        f"{ADMIN_URL}/questions",
        headers=setup.admin_headers,
        json={
            "game_code": "admin_question_game",
            "question_data": {"text": "Test question?", "options": ["A", "B"]},
            "correct_answer": 0,
            "difficulty": "easy",
        },
    )
    assert question.status_code == 201

    questions = await client.get(
        f"{ADMIN_URL}/questions",
        headers=setup.admin_headers,
        params={"game_code": "admin_question_game"},
    )
    assert questions.json()["meta"]["total"] == 1

    audit_count = await db_session.scalar(
        select(func.count()).select_from(AuditLog)
    )
    assert audit_count >= 4


async def test_admin_settings_versions_and_daily_rewards(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    setting = await client.put(
        f"{ADMIN_URL}/settings/economy",
        headers=setup.admin_headers,
        json={"value": {"starting_coins": 1200}, "description": "Economy"},
    )
    assert setting.status_code == 200
    settings_list = await client.get(
        f"{ADMIN_URL}/settings", headers=setup.admin_headers
    )
    assert settings_list.json()["data"][0]["key"] == "economy"

    version = await client.post(
        f"{ADMIN_URL}/content-versions",
        headers=setup.admin_headers,
        json={"content_type": "players", "version": "v1", "notes": "init"},
    )
    assert version.status_code == 200
    duplicate = await client.post(
        f"{ADMIN_URL}/content-versions",
        headers=setup.admin_headers,
        json={"content_type": "players", "version": "v1"},
    )
    assert duplicate.status_code == 409

    reward = await client.put(
        f"{ADMIN_URL}/daily-login-rewards/1",
        headers=setup.admin_headers,
        json={"coins": 100, "xp": 20},
    )
    assert reward.status_code == 200
    rewards = await client.get(
        f"{ADMIN_URL}/daily-login-rewards",
        headers=setup.admin_headers,
    )
    assert rewards.json()["data"][0]["day_number"] == 1


async def test_seed_admin_is_idempotent(
    db_session: AsyncSession, monkeypatch
) -> None:
    monkeypatch.setenv("ADMIN_EMAIL", "seed-admin@example.com")
    monkeypatch.setenv("ADMIN_USERNAME", "seed_admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "SeedPassword123")

    first = await seed_admin(db_session)
    second = await seed_admin(db_session)

    assert first.id == second.id
    assert first.role == UserRole.SUPERADMIN.value
    assert first.email_verified is True
    count = await db_session.scalar(
        select(func.count())
        .select_from(User)
        .where(User.email == "seed-admin@example.com")
    )
    assert count == 1


async def test_admin_matches_filters_popularity_and_upload(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    from pathlib import Path

    setup = await _setup(client, db_session)
    await create_game_type(
        db_session,
        code="advanced_game",
        name="Advanced Game",
        description="Admin match test",
        config={"time_limit_seconds": 60, "max_score": 1000},
    )
    await db_session.commit()

    started = await client.post(
        f"{API}/games/advanced_game/start",
        headers=setup.user_headers,
    )
    completed = await client.post(
        f"{API}/games/sessions/{started.json()['data']['session_id']}/complete",
        headers=setup.user_headers,
        json={"score": 42},
    )
    assert completed.status_code == 200

    filtered_users = await client.get(
        f"{ADMIN_URL}/users",
        headers=setup.admin_headers,
        params={"role": "admin", "status": "active"},
    )
    assert filtered_users.status_code == 200
    assert filtered_users.json()["meta"]["total"] == 1
    assert filtered_users.json()["data"][0]["role"] == "admin"

    matches = await client.get(
        f"{ADMIN_URL}/matches",
        headers=setup.admin_headers,
        params={"game_code": "advanced_game"},
    )
    assert matches.status_code == 200
    body = matches.json()
    assert body["meta"]["total"] == 1
    assert body["data"][0]["source"] == "solo"
    assert body["data"][0]["participants"][0]["score"] == 42

    popularity = await client.get(
        f"{ADMIN_URL}/analytics/games",
        headers=setup.admin_headers,
    )
    assert popularity.status_code == 200
    game = next(
        item
        for item in popularity.json()["data"]
        if item["game_code"] == "advanced_game"
    )
    assert game["sessions"] == 1
    assert game["completed"] == 1
    assert game["unique_players"] == 1
    assert game["average_score"] == 42.0

    upload = await client.post(
        f"{ADMIN_URL}/uploads",
        headers=setup.admin_headers,
        files={
            "file": (
                "avatar.png",
                b"\x89PNG\r\n\x1a\nfake",
                "image/png",
            )
        },
    )
    assert upload.status_code == 201
    upload_data = upload.json()["data"]
    assert upload_data["url"].startswith(settings.media_url_prefix)
    stored = Path(settings.media_root) / upload_data["filename"]
    assert stored.exists()
    stored.unlink()

async def test_admin_quiz_player_requires_complete_data(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    incomplete = await client.post(
        f"{ADMIN_URL}/players",
        headers=setup.admin_headers,
        json={
            "external_id": "quiz-incomplete",
            "full_name": "Incomplete Legend",
            "short_name": "I. Legend",
            "nationality": "Brazil",
            "primary_position": "ST",
            "current_club": "Legend Club",
            "league": "Legend League",
            "quiz_enabled": True,
        },
    )
    assert incomplete.status_code == 400
    assert incomplete.json()["error"]["code"] == "INCOMPLETE_QUIZ_PLAYER"

    created = await client.post(
        f"{ADMIN_URL}/players",
        headers=setup.admin_headers,
        json={
            "external_id": "quiz-complete",
            "full_name": "Complete Legend",
            "short_name": "C. Legend",
            "nationality": "Brazil",
            "primary_position": "ST",
            "current_club": "Legend Club",
            "league": "Legend League",
            "popularity_level": 5,
            "quiz_enabled": True,
            "career_entries": [
                {
                    "team_name": "Legend Club",
                    "league": "Legend League",
                    "country": "Brazil",
                    "start_year": 1990,
                    "end_year": 2000,
                }
            ],
        },
    )
    assert created.status_code == 201
    player_id = created.json()["data"]["id"]

    career = await client.get(
        f"{ADMIN_URL}/players/{player_id}/career",
        headers=setup.admin_headers,
    )
    assert career.status_code == 200
    assert len(career.json()["data"]) == 1
    assert career.json()["data"][0]["country"] == "Brazil"
