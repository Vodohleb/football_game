import json

from httpx import AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.economy.models import Wallet, WalletTransaction
from app.modules.profiles.models import Profile
from app.modules.users.models import User

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
LOGIN_URL = f"{API}/auth/login"
REFRESH_URL = f"{API}/auth/refresh"
LOGOUT_URL = f"{API}/auth/logout"
VERIFY_EMAIL_URL = f"{API}/auth/verify-email"
FORGOT_URL = f"{API}/auth/forgot-password"
RESET_URL = f"{API}/auth/reset-password"
ME_URL = f"{API}/auth/me"

EMAIL = "player@example.com"
USERNAME = "player"
PASSWORD = "Password123"


async def _register(
    client: AsyncClient,
    email: str = EMAIL,
    username: str = USERNAME,
    password: str = PASSWORD,
) -> Response:
    return await client.post(
        REGISTER_URL,
        json={"email": email, "username": username, "password": password},
    )


async def _login(
    client: AsyncClient,
    email: str = EMAIL,
    password: str = PASSWORD,
) -> Response:
    return await client.post(LOGIN_URL, json={"email": email, "password": password})


async def test_register_creates_user_profile_and_wallet(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await _register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["user"]["email"] == EMAIL
    assert data["user"]["username"] == USERNAME
    assert data["user"]["email_verified"] is False
    assert data["tokens"]["access_token"]
    assert data["tokens"]["token_type"] == "bearer"
    assert data["verification_token"]
    assert client.cookies.get(settings.refresh_cookie_name)
    assert "password_hash" not in json.dumps(body)

    user = await db_session.scalar(select(User).where(User.email == EMAIL))
    assert user is not None
    assert user.role == "user"
    assert user.status == "active"

    profile = await db_session.scalar(select(Profile).where(Profile.user_id == user.id))
    wallet = await db_session.scalar(select(Wallet).where(Wallet.user_id == user.id))
    transaction = await db_session.scalar(
        select(WalletTransaction).where(WalletTransaction.user_id == user.id)
    )

    assert profile is not None
    assert profile.display_name == USERNAME
    assert profile.level == 1
    assert wallet is not None
    assert wallet.balance == settings.starting_coins
    assert transaction is not None
    assert transaction.amount == settings.starting_coins
    assert transaction.balance_after == settings.starting_coins


async def test_register_rejects_duplicate_email(client: AsyncClient) -> None:
    await _register(client, email="Player@Example.com")
    response = await _register(client, email="player@example.com", username="player2")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


async def test_register_rejects_duplicate_username(client: AsyncClient) -> None:
    await _register(client)
    response = await _register(client, email="other@example.com")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


async def test_register_rejects_weak_password(client: AsyncClient) -> None:
    response = await client.post(
        REGISTER_URL,
        json={"email": EMAIL, "username": USERNAME, "password": "short"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_login_and_current_user(client: AsyncClient) -> None:
    await _register(client)

    login = await _login(client)
    assert login.status_code == 200
    access_token = login.json()["data"]["tokens"]["access_token"]
    assert login.json()["data"]["user"]["username"] == USERNAME

    me = await client.get(
        ME_URL, headers={"Authorization": f"Bearer {access_token}"}
    )
    assert me.status_code == 200
    data = me.json()["data"]
    assert data["user"]["email"] == EMAIL
    assert data["profile"]["level"] == 1
    assert data["wallet"]["balance"] == settings.starting_coins


async def test_login_rejects_wrong_password_and_unknown_email(
    client: AsyncClient,
) -> None:
    await _register(client)

    wrong_password = await _login(client, password="WrongPassword123")
    assert wrong_password.status_code == 401
    assert wrong_password.json()["error"]["code"] == "UNAUTHORIZED"

    unknown_email = await _login(client, email="unknown@example.com")
    assert unknown_email.status_code == 401


async def test_me_requires_access_token(client: AsyncClient) -> None:
    response = await client.get(ME_URL)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


async def test_refresh_rotates_and_revokes_on_reuse(client: AsyncClient) -> None:
    await _register(client)
    old_refresh = client.cookies.get(settings.refresh_cookie_name)
    assert old_refresh

    refreshed = await client.post(REFRESH_URL)
    assert refreshed.status_code == 200
    new_refresh = client.cookies.get(settings.refresh_cookie_name)
    assert new_refresh
    assert new_refresh != old_refresh

    client.cookies.clear()
    reused = await client.post(REFRESH_URL, json={"refresh_token": old_refresh})
    assert reused.status_code == 401

    after_reuse = await client.post(REFRESH_URL, json={"refresh_token": new_refresh})
    assert after_reuse.status_code == 401


async def test_logout_revokes_refresh_token(client: AsyncClient) -> None:
    await _register(client)
    refresh_token = client.cookies.get(settings.refresh_cookie_name)

    logout = await client.post(LOGOUT_URL)
    assert logout.status_code == 200
    assert client.cookies.get(settings.refresh_cookie_name) is None

    refresh = await client.post(
        REFRESH_URL, json={"refresh_token": refresh_token}
    )
    assert refresh.status_code == 401


async def test_verify_email(client: AsyncClient) -> None:
    registration = await _register(client)
    verification_token = registration.json()["data"]["verification_token"]

    verify = await client.post(
        VERIFY_EMAIL_URL, json={"token": verification_token}
    )
    assert verify.status_code == 200

    login = await _login(client)
    access_token = login.json()["data"]["tokens"]["access_token"]
    me = await client.get(
        ME_URL, headers={"Authorization": f"Bearer {access_token}"}
    )
    assert me.json()["data"]["user"]["email_verified"] is True

    invalid = await client.post(VERIFY_EMAIL_URL, json={"token": "invalid-token"})
    assert invalid.status_code == 400


async def test_forgot_and_reset_password(client: AsyncClient) -> None:
    await _register(client)
    old_refresh = client.cookies.get(settings.refresh_cookie_name)

    forgot = await client.post(FORGOT_URL, json={"email": EMAIL})
    assert forgot.status_code == 200
    reset_token = forgot.json()["data"]["reset_token"]
    assert reset_token

    reset = await client.post(
        RESET_URL,
        json={"token": reset_token, "new_password": "NewPassword456"},
    )
    assert reset.status_code == 200

    reuse = await client.post(
        RESET_URL,
        json={"token": reset_token, "new_password": "AnotherPassword789"},
    )
    assert reuse.status_code == 400

    old_login = await _login(client)
    assert old_login.status_code == 401

    new_login = await _login(client, password="NewPassword456")
    assert new_login.status_code == 200

    client.cookies.clear()
    old_refresh_response = await client.post(
        REFRESH_URL, json={"refresh_token": old_refresh}
    )
    assert old_refresh_response.status_code == 401


async def test_forgot_password_does_not_leak_unknown_email(
    client: AsyncClient,
) -> None:
    response = await client.post(FORGOT_URL, json={"email": "unknown@example.com"})

    assert response.status_code == 200
    assert response.json()["data"]["reset_token"] is None


async def test_login_rate_limit(
    client: AsyncClient, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "login_rate_limit", 2)
    monkeypatch.setattr(settings, "login_rate_window_seconds", 60)
    await _register(client)

    for _ in range(2):
        response = await _login(client, password="WrongPassword123")
        assert response.status_code == 401

    limited = await _login(client, password="WrongPassword123")
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
