from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.profiles.models import Profile
from app.modules.users.models import UserSettings

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
ME_URL = f"{API}/users/me"
SETTINGS_URL = f"{API}/users/me/settings"

PASSWORD = "Password123"


async def _create_user(
    client: AsyncClient,
    email: str = "player@example.com",
    username: str = "player",
) -> tuple[dict[str, str], str]:
    response = await client.post(
        REGISTER_URL,
        json={"email": email, "username": username, "password": PASSWORD},
    )
    assert response.status_code == 201
    data = response.json()["data"]
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}
    return headers, data["user"]["id"]


async def test_get_own_profile(client: AsyncClient) -> None:
    headers, _ = await _create_user(client)

    response = await client.get(ME_URL, headers=headers)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["user"]["email"] == "player@example.com"
    assert data["user"]["username"] == "player"
    assert data["profile"]["level"] == 1
    assert data["wallet"]["balance"] == settings.starting_coins


async def test_get_own_profile_requires_auth(client: AsyncClient) -> None:
    response = await client.get(ME_URL)

    assert response.status_code == 401


async def test_update_own_profile(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id = await _create_user(client)

    response = await client.patch(
        ME_URL,
        headers=headers,
        json={
            "username": "new_name",
            "display_name": "New Name",
            "avatar_url": "https://example.com/avatar.png",
        },
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["user"]["username"] == "new_name"
    assert data["profile"]["display_name"] == "New Name"
    assert data["profile"]["avatar_url"] == "https://example.com/avatar.png"

    profile = await db_session.scalar(
        select(Profile).where(Profile.user_id == UUID(user_id))
    )
    assert profile is not None
    assert profile.display_name == "New Name"
    assert profile.avatar_url == "https://example.com/avatar.png"


async def test_update_profile_rejects_duplicate_username(
    client: AsyncClient,
) -> None:
    await _create_user(client, email="first@example.com", username="first")
    headers, _ = await _create_user(
        client, email="second@example.com", username="second"
    )

    response = await client.patch(
        ME_URL, headers=headers, json={"username": "first"}
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


async def test_update_profile_validation(client: AsyncClient) -> None:
    headers, _ = await _create_user(client)

    empty = await client.patch(ME_URL, headers=headers, json={})
    assert empty.status_code == 400

    short_username = await client.patch(
        ME_URL, headers=headers, json={"username": "ab"}
    )
    assert short_username.status_code == 422

    bad_avatar = await client.patch(
        ME_URL, headers=headers, json={"avatar_url": "not-a-url"}
    )
    assert bad_avatar.status_code == 422


async def test_public_profile_hides_private_fields(client: AsyncClient) -> None:
    _, user_id = await _create_user(client)

    response = await client.get(f"{API}/users/{user_id}/profile")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["username"] == "player"
    assert data["level"] == 1
    assert data["total_games"] == 0
    assert data["win_rate"] == 0.0
    assert data["overall_rating"] == settings.default_rating
    assert data["achievements_count"] == 0
    for private_field in ("id", "email", "role", "status", "wallet", "password_hash"):
        assert private_field not in data


async def test_public_profile_not_found(client: AsyncClient) -> None:
    response = await client.get(f"{API}/users/{uuid4()}/profile")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


async def test_public_profile_by_username(client: AsyncClient) -> None:
    _, user_id = await _create_user(client)
    response = await client.get(
        f"{API}/users/by-username/player/profile"
    )
    assert response.status_code == 200
    assert response.json()["data"]["username"] == "player"

    statistics = await client.get(
        f"{API}/users/by-username/player/statistics"
    )
    assert statistics.status_code == 200
    assert statistics.json()["data"]["username"] == "player"
    assert statistics.json()["data"]["overall"]["total_games"] == 0

    missing = await client.get(
        f"{API}/users/by-username/missing/profile"
    )
    assert missing.status_code == 404


async def test_statistics_aggregates_profile(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, user_id = await _create_user(client)

    profile = await db_session.scalar(
        select(Profile).where(Profile.user_id == UUID(user_id))
    )
    assert profile is not None
    profile.total_games = 4
    profile.wins = 3
    profile.losses = 1
    profile.level = 2
    profile.xp = 150
    await db_session.commit()

    response = await client.get(f"{API}/users/{user_id}/statistics")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["username"] == "player"
    assert data["overall"]["total_games"] == 4
    assert data["overall"]["wins"] == 3
    assert data["overall"]["losses"] == 1
    assert data["overall"]["win_rate"] == 75.0
    assert data["overall"]["level"] == 2
    assert data["overall"]["xp"] == 150
    assert data["overall_rating"] == settings.default_rating
    assert data["games"] == []
    assert data["achievements"] == []


async def test_settings_defaults_and_update(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id = await _create_user(client)

    defaults = await client.get(SETTINGS_URL, headers=headers)
    assert defaults.status_code == 200
    data = defaults.json()["data"]
    assert data == {
        "language": "ru",
        "theme": "dark",
        "email_notifications": True,
        "push_notifications": False,
        "show_online_status": True,
    }

    updated = await client.patch(
        SETTINGS_URL,
        headers=headers,
        json={"theme": "light", "email_notifications": False},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["theme"] == "light"
    assert updated.json()["data"]["email_notifications"] is False

    persisted = await client.get(SETTINGS_URL, headers=headers)
    assert persisted.json()["data"]["theme"] == "light"
    assert persisted.json()["data"]["email_notifications"] is False

    count = await db_session.scalar(
        select(func.count())
        .select_from(UserSettings)
        .where(UserSettings.user_id == UUID(user_id))
    )
    assert count == 1


async def test_settings_validation(client: AsyncClient) -> None:
    headers, _ = await _create_user(client)

    response = await client.patch(
        SETTINGS_URL, headers=headers, json={"theme": "neon"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_settings_requires_auth(client: AsyncClient) -> None:
    response = await client.get(SETTINGS_URL)

    assert response.status_code == 401
