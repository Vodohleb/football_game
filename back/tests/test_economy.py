import asyncio
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import WalletTransactionType
from app.core.database import SessionFactory
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    InsufficientBalanceError,
    NotFoundError,
)
from app.modules.economy import repository as economy_repo
from app.modules.economy.models import WalletTransaction, XpAward
from app.modules.profiles import repository as profiles_repo
from app.services import reward_service, wallet_service
from app.utils.pagination import PageParams

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
WALLET_URL = f"{API}/economy/wallet"
TRANSACTIONS_URL = f"{API}/economy/transactions"
PROGRESS_URL = f"{API}/economy/progress"
PASSWORD = "Password123"


async def _register(
    client: AsyncClient,
    email: str = "economy@example.com",
    username: str = "economy_user",
) -> tuple[dict[str, str], UUID]:
    response = await client.post(
        REGISTER_URL,
        json={"email": email, "username": username, "password": PASSWORD},
    )
    assert response.status_code == 201
    data = response.json()["data"]
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}
    return headers, UUID(data["user"]["id"])


async def test_wallet_and_starting_transaction(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _ = await _register(client)

    wallet = await client.get(WALLET_URL, headers=headers)
    assert wallet.status_code == 200
    assert wallet.json()["data"]["balance"] == settings.starting_coins
    assert wallet.json()["data"]["updated_at"]

    transactions = await client.get(TRANSACTIONS_URL, headers=headers)
    assert transactions.status_code == 200
    body = transactions.json()
    assert body["meta"]["total"] == 1
    first = body["data"][0]
    assert first["type"] == WalletTransactionType.ADMIN_ADJUSTMENT.value
    assert first["amount"] == settings.starting_coins
    assert first["balance_after"] == settings.starting_coins

    unauthenticated = await client.get(WALLET_URL)
    assert unauthenticated.status_code == 401


async def test_credit_debit_and_idempotency(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, user_id = await _register(client)

    credit_tx = await wallet_service.credit(
        db_session,
        user_id=user_id,
        amount=500,
        reason="Test reward",
        idempotency_key="credit-1",
    )
    assert credit_tx.amount == 500
    assert credit_tx.balance_after == settings.starting_coins + 500

    repeated = await wallet_service.credit(
        db_session,
        user_id=user_id,
        amount=500,
        reason="Test reward",
        idempotency_key="credit-1",
    )
    assert repeated.id == credit_tx.id

    wallet = await economy_repo.get_wallet(db_session, user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 500

    with pytest.raises(ConflictError):
        await wallet_service.credit(
            db_session,
            user_id=user_id,
            amount=600,
            reason="Different amount",
            idempotency_key="credit-1",
        )

    with pytest.raises(BadRequestError):
        await wallet_service.credit(
            db_session, user_id=user_id, amount=0, reason="Zero"
        )

    with pytest.raises(BadRequestError):
        await wallet_service.debit(
            db_session, user_id=user_id, amount=-5, reason="Negative"
        )

    with pytest.raises(InsufficientBalanceError):
        await wallet_service.debit(
            db_session,
            user_id=user_id,
            amount=10_000,
            reason="Too much",
        )

    wallet = await economy_repo.get_wallet(db_session, user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 500

    debit_tx = await wallet_service.debit(
        db_session,
        user_id=user_id,
        amount=200,
        reason="Pack purchase",
        transaction_type=WalletTransactionType.PACK_PURCHASE,
    )
    assert debit_tx.amount == -200
    assert debit_tx.balance_after == settings.starting_coins + 300

    with pytest.raises(NotFoundError):
        await wallet_service.credit(
            db_session, user_id=uuid4(), amount=10, reason="Unknown user"
        )


async def test_concurrent_debits_are_serialized(client: AsyncClient) -> None:
    _, user_id = await _register(client, email="concurrent@example.com", username="concurrent")

    async def do_debit() -> WalletTransaction:
        async with SessionFactory() as session:
            return await wallet_service.debit(
                session,
                user_id=user_id,
                amount=200,
                reason="Concurrent debit",
                transaction_type=WalletTransactionType.PACK_PURCHASE,
            )

    await asyncio.gather(do_debit(), do_debit())

    async with SessionFactory() as session:
        wallet = await economy_repo.get_wallet(session, user_id)
        assert wallet is not None
        assert wallet.balance == settings.starting_coins - 400

        _, total = await economy_repo.list_transactions(
            session,
            user_id=user_id,
            transaction_type=WalletTransactionType.PACK_PURCHASE.value,
            page=PageParams(page=1, limit=10),
        )
        assert total == 2


async def test_concurrent_idempotent_credit_applied_once(
    client: AsyncClient,
) -> None:
    _, user_id = await _register(
        client, email="idempotent@example.com", username="idempotent"
    )

    async def do_credit() -> WalletTransaction:
        async with SessionFactory() as session:
            return await wallet_service.credit(
                session,
                user_id=user_id,
                amount=100,
                reason="Idempotent reward",
                idempotency_key="same-key",
            )

    first, second = await asyncio.gather(do_credit(), do_credit())
    assert first.id == second.id

    async with SessionFactory() as session:
        wallet = await economy_repo.get_wallet(session, user_id)
        assert wallet is not None
        assert wallet.balance == settings.starting_coins + 100

        count = await session.scalar(
            select(func.count())
            .select_from(WalletTransaction)
            .where(
                WalletTransaction.user_id == user_id,
                WalletTransaction.idempotency_key == "same-key",
            )
        )
        assert count == 1


async def test_grant_xp_levels_and_progress(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id = await _register(client, email="xp@example.com", username="xp_user")

    first = await reward_service.grant_xp(db_session, user_id, 100)
    await db_session.commit()

    assert first.award.old_level == 1
    assert first.award.new_level == 2
    assert first.award.level_up is True
    assert first.award.xp_after == 100

    progress = await client.get(PROGRESS_URL, headers=headers)
    data = progress.json()["data"]
    assert data["level"] == 2
    assert data["xp"] == 100
    assert data["current_level_xp"] == 100
    assert data["next_level_xp"] == 250
    assert data["xp_to_next_level"] == 150
    assert data["progress_percent"] == 0.0
    assert data["max_level"] == settings.max_level

    second = await reward_service.grant_xp(db_session, user_id, 150)
    await db_session.commit()
    assert second.award.new_level == 3

    progress = await client.get(PROGRESS_URL, headers=headers)
    assert progress.json()["data"]["level"] == 3
    assert progress.json()["data"]["xp"] == 250


async def test_xp_idempotency(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, user_id = await _register(client, email="xp-idem@example.com", username="xp_idem")

    first = await reward_service.grant_xp(
        db_session, user_id, 50, idempotency_key="xp-1"
    )
    await db_session.commit()

    second = await reward_service.grant_xp(
        db_session, user_id, 50, idempotency_key="xp-1"
    )
    await db_session.commit()

    assert second.already_applied is True
    assert second.award.id == first.award.id

    profile = await profiles_repo.get_profile(db_session, user_id)
    assert profile is not None
    assert profile.xp == 50

    count = await db_session.scalar(
        select(func.count())
        .select_from(XpAward)
        .where(XpAward.user_id == user_id, XpAward.idempotency_key == "xp-1")
    )
    assert count == 1

    with pytest.raises(ConflictError):
        await reward_service.grant_xp(
            db_session, user_id, 60, idempotency_key="xp-1"
        )


async def test_level_up_reward(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "level_up_reward_coins", 50)
    _, user_id = await _register(client, email="level@example.com", username="level_user")

    await reward_service.grant_xp(db_session, user_id, 100)
    await db_session.commit()

    wallet = await economy_repo.get_wallet(db_session, user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 50

    transactions, total = await economy_repo.list_transactions(
        db_session,
        user_id=user_id,
        transaction_type=WalletTransactionType.GAME_REWARD.value,
        page=PageParams(page=1, limit=10),
    )
    assert total == 1
    assert transactions[0].amount == 50
    assert transactions[0].description == "Level up reward (level 2)"

    await reward_service.grant_xp(db_session, user_id, 100)
    await db_session.commit()

    wallet = await economy_repo.get_wallet(db_session, user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins + 50


async def test_grant_game_rewards_is_idempotent(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, user_id = await _register(client, email="game@example.com", username="game_user")
    reference_id = uuid4()

    result = await reward_service.grant_game_rewards(
        db_session,
        user_id,
        coins=100,
        xp=50,
        reference_id=reference_id,
        idempotency_key="game-complete-1",
        description="Game reward",
    )
    await db_session.commit()

    assert result.already_applied is False
    assert result.coins_transaction is not None
    assert result.xp_award is not None

    repeated = await reward_service.grant_game_rewards(
        db_session,
        user_id,
        coins=100,
        xp=50,
        reference_id=reference_id,
        idempotency_key="game-complete-1",
        description="Game reward",
    )
    await db_session.commit()

    assert repeated.already_applied is True

    wallet = await economy_repo.get_wallet(db_session, user_id)
    profile = await profiles_repo.get_profile(db_session, user_id)
    assert wallet is not None
    assert profile is not None
    assert wallet.balance == settings.starting_coins + 100
    assert profile.xp == 50

    transaction_count = await db_session.scalar(
        select(func.count())
        .select_from(WalletTransaction)
        .where(
            WalletTransaction.user_id == user_id,
            WalletTransaction.idempotency_key == "game-complete-1",
        )
    )
    award_count = await db_session.scalar(
        select(func.count())
        .select_from(XpAward)
        .where(
            XpAward.user_id == user_id,
            XpAward.idempotency_key == "game-complete-1",
        )
    )
    assert transaction_count == 1
    assert award_count == 1


async def test_transactions_endpoint_filters_and_pagination(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id = await _register(client, email="tx@example.com", username="tx_user")

    await wallet_service.credit(
        db_session,
        user_id=user_id,
        amount=100,
        reason="Reward",
        idempotency_key="tx-api-1",
    )
    await wallet_service.debit(
        db_session,
        user_id=user_id,
        amount=40,
        reason="Pack",
    )

    rewards = await client.get(
        TRANSACTIONS_URL,
        headers=headers,
        params={"type": WalletTransactionType.GAME_REWARD.value},
    )
    assert rewards.status_code == 200
    assert rewards.json()["meta"]["total"] == 1
    assert rewards.json()["data"][0]["type"] == "GAME_REWARD"

    all_transactions = await client.get(TRANSACTIONS_URL, headers=headers)
    assert all_transactions.json()["meta"]["total"] == 3

    first_page = await client.get(
        TRANSACTIONS_URL, headers=headers, params={"limit": 2}
    )
    assert len(first_page.json()["data"]) == 2
    assert first_page.json()["meta"]["total_pages"] == 2

    invalid = await client.get(
        TRANSACTIONS_URL, headers=headers, params={"type": "UNKNOWN"}
    )
    assert invalid.status_code == 422
