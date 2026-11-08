import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import WalletTransactionType
from app.core.database import SessionFactory
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.economy import repository as economy_repo
from app.modules.economy.models import WalletTransaction
from app.modules.packs import service as pack_service
from app.modules.packs.models import Pack, PackOpening, PackRarityProbability
from scripts.seed_packs import DEMO_PACKS, seed_demo_packs
from tests.factories import (
    create_card,
    create_pack,
    create_player,
    create_probability,
)

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
PACKS_URL = f"{API}/packs"
HISTORY_URL = f"{API}/users/me/packs/history"
PASSWORD = "Password123"


@dataclass
class PackSetup:
    headers: dict[str, str]
    user_id: UUID
    cards: dict[str, PlayerCard]
    starter: Pack
    premium: Pack
    broken: Pack
    empty: Pack
    expired: Pack
    inactive: Pack


async def _register(client: AsyncClient) -> tuple[dict[str, str], UUID]:
    response = await client.post(
        REGISTER_URL,
        json={
            "email": "packs@example.com",
            "username": "packs_user",
            "password": PASSWORD,
        },
    )
    assert response.status_code == 201
    data = response.json()["data"]
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}
    return headers, UUID(data["user"]["id"])


async def _create_card_pools(db: AsyncSession) -> dict[str, PlayerCard]:
    player = await create_player(
        db,
        external_id="pack-player",
        full_name="Pack Player",
        short_name="P. Player",
    )
    cards: dict[str, PlayerCard] = {}
    for rarity, rating in (
        ("common", 70),
        ("rare", 80),
        ("special", 85),
        ("world_class", 89),
    ):
        cards[rarity] = await create_card(
            db,
            player,
            card_name=f"Pack {rarity}",
            rarity=rarity,
            overall_rating=rating,
        )
    return cards


async def _make_pack(
    db: AsyncSession,
    *,
    code: str,
    price: int,
    cards_count: int,
    probabilities: list[tuple[str, str, bool]],
    is_active: bool = True,
    available_to: datetime | None = None,
    category: str = "standard",
    min_rarity: str | None = None,
    purchase_limit_per_user: int | None = None,
    purchase_limit_period: str | None = None,
    walkout_min_rarity: str | None = None,
    walkout_min_overall: int | None = None,
) -> Pack:
    pack = await create_pack(
        db,
        code=code,
        name=code.title(),
        price=price,
        cards_count=cards_count,
        is_active=is_active,
        available_to=available_to,
        category=category,
        min_rarity=min_rarity,
        purchase_limit_per_user=purchase_limit_per_user,
        purchase_limit_period=purchase_limit_period,
        walkout_min_rarity=walkout_min_rarity,
        walkout_min_overall=walkout_min_overall,
    )
    for rarity, probability, guaranteed in probabilities:
        await create_probability(
            db,
            pack,
            rarity=rarity,
            probability=Decimal(probability),
            guaranteed=guaranteed,
        )
    return pack


async def _setup_packs(
    client: AsyncClient, db: AsyncSession
) -> PackSetup:
    headers, user_id = await _register(client)
    cards = await _create_card_pools(db)

    starter = await _make_pack(
        db,
        code="starter",
        price=300,
        cards_count=3,
        probabilities=[
            ("common", "70.00", False),
            ("rare", "30.00", True),
        ],
    )
    premium = await _make_pack(
        db,
        code="premium",
        price=1500,
        cards_count=1,
        probabilities=[("common", "100.00", False)],
    )
    broken = await _make_pack(
        db,
        code="broken",
        price=100,
        cards_count=1,
        probabilities=[("common", "50.00", False)],
    )
    empty = await _make_pack(
        db,
        code="empty",
        price=100,
        cards_count=1,
        probabilities=[("legend", "100.00", False)],
    )
    expired = await _make_pack(
        db,
        code="expired",
        price=100,
        cards_count=1,
        probabilities=[("common", "100.00", False)],
        available_to=datetime(2020, 1, 1, tzinfo=UTC),
    )
    inactive = await _make_pack(
        db,
        code="inactive",
        price=100,
        cards_count=1,
        probabilities=[("common", "100.00", False)],
        is_active=False,
    )
    await db.commit()

    return PackSetup(
        headers=headers,
        user_id=user_id,
        cards=cards,
        starter=starter,
        premium=premium,
        broken=broken,
        empty=empty,
        expired=expired,
        inactive=inactive,
    )


def _open_headers(headers: dict[str, str], key: str) -> dict[str, str]:
    return {**headers, "Idempotency-Key": key}


def test_choose_rarity_boundaries() -> None:
    weights = [("common", 5000), ("rare", 5000)]

    assert pack_service.choose_rarity(weights, 0) == "common"
    assert pack_service.choose_rarity(weights, 4999) == "common"
    assert pack_service.choose_rarity(weights, 5000) == "rare"
    assert pack_service.choose_rarity(weights, 9999) == "rare"


def test_build_weights() -> None:
    probabilities = [
        SimpleNamespace(rarity="common", probability=Decimal("70.00")),
        SimpleNamespace(rarity="rare", probability=Decimal("30.00")),
    ]

    assert pack_service.build_weights(probabilities) == [
        ("common", 7000),
        ("rare", 3000),
    ]


async def test_list_and_detail(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)

    response = await client.get(PACKS_URL)
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total"] == 4
    assert {
        pack["code"] for pack in body["data"]
    } == {"starter", "premium", "broken", "empty"}

    starter = next(
        pack for pack in body["data"] if pack["code"] == "starter"
    )
    assert starter["price"] == 300
    assert starter["cards_count"] == 3
    probabilities = {
        item["rarity"]: item for item in starter["probabilities"]
    }
    assert probabilities["common"]["probability"] == 70.0
    assert probabilities["rare"]["guaranteed"] is True

    detail = await client.get(f"{PACKS_URL}/{setup.starter.id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["available_to"] is None

    expired = await client.get(f"{PACKS_URL}/{setup.expired.id}")
    assert expired.status_code == 404

    missing = await client.get(f"{PACKS_URL}/{uuid4()}")
    assert missing.status_code == 404


async def test_open_pack_success(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)

    response = await client.post(
        f"{PACKS_URL}/{setup.starter.id}/open",
        headers=_open_headers(setup.headers, "pack-open-1"),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["pack_name"] == "Starter"
    assert data["coins_spent"] == 300
    assert data["balance"] == 700
    assert len(data["cards"]) == 3
    assert all(card["acquired_from"] == "pack" for card in data["cards"])
    rarities = {card["card"]["rarity"] for card in data["cards"]}
    assert "rare" in rarities
    assert rarities <= {"common", "rare"}

    user_card_count = await db_session.scalar(
        select(func.count())
        .select_from(UserCard)
        .where(UserCard.user_id == setup.user_id)
    )
    assert user_card_count == 3

    opening = await db_session.scalar(
        select(PackOpening).where(
            PackOpening.id == UUID(data["opening_id"])
        )
    )
    assert opening is not None
    assert opening.coins_spent == 300
    assert opening.balance_after == 700
    assert len(opening.cards_received) == 3
    assert opening.idempotency_key == "pack-open-1"

    transaction = await db_session.scalar(
        select(WalletTransaction).where(
            WalletTransaction.idempotency_key == "pack:pack-open-1"
        )
    )
    assert transaction is not None
    assert transaction.amount == -300
    assert transaction.type == WalletTransactionType.PACK_PURCHASE.value
    assert transaction.balance_after == 700
    assert transaction.reference_id == opening.id


async def test_open_pack_is_idempotent(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)
    url = f"{PACKS_URL}/{setup.starter.id}/open"
    headers = _open_headers(setup.headers, "idempotent-open")

    first = await client.post(url, headers=headers)
    second = await client.post(url, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    first_data = first.json()["data"]
    second_data = second.json()["data"]
    assert first_data["opening_id"] == second_data["opening_id"]
    assert [card["id"] for card in first_data["cards"]] == [
        card["id"] for card in second_data["cards"]
    ]
    assert second_data["balance"] == 700

    opening_count = await db_session.scalar(
        select(func.count())
        .select_from(PackOpening)
        .where(PackOpening.user_id == setup.user_id)
    )
    user_card_count = await db_session.scalar(
        select(func.count())
        .select_from(UserCard)
        .where(UserCard.user_id == setup.user_id)
    )
    transaction_count = await db_session.scalar(
        select(func.count())
        .select_from(WalletTransaction)
        .where(
            WalletTransaction.user_id == setup.user_id,
            WalletTransaction.type == WalletTransactionType.PACK_PURCHASE.value,
        )
    )
    assert opening_count == 1
    assert user_card_count == 3
    assert transaction_count == 1

    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    assert wallet is not None
    assert wallet.balance == 700


async def test_open_pack_requires_idempotency_key(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)

    response = await client.post(
        f"{PACKS_URL}/{setup.starter.id}/open",
        headers=setup.headers,
    )

    assert response.status_code == 422


async def test_open_pack_insufficient_balance(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)

    response = await client.post(
        f"{PACKS_URL}/{setup.premium.id}/open",
        headers=_open_headers(setup.headers, "expensive-pack"),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INSUFFICIENT_BALANCE"

    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins

    opening_count = await db_session.scalar(
        select(func.count())
        .select_from(PackOpening)
        .where(PackOpening.user_id == setup.user_id)
    )
    user_card_count = await db_session.scalar(
        select(func.count())
        .select_from(UserCard)
        .where(UserCard.user_id == setup.user_id)
    )
    assert opening_count == 0
    assert user_card_count == 0


async def test_open_pack_invalid_configuration(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)

    broken = await client.post(
        f"{PACKS_URL}/{setup.broken.id}/open",
        headers=_open_headers(setup.headers, "broken-pack"),
    )
    assert broken.status_code == 409
    assert broken.json()["error"]["code"] == "PACK_UNAVAILABLE"

    empty = await client.post(
        f"{PACKS_URL}/{setup.empty.id}/open",
        headers=_open_headers(setup.headers, "empty-pack"),
    )
    assert empty.status_code == 409
    assert empty.json()["error"]["code"] == "PACK_UNAVAILABLE"

    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    assert wallet is not None
    assert wallet.balance == settings.starting_coins

    opening_count = await db_session.scalar(
        select(func.count())
        .select_from(PackOpening)
        .where(PackOpening.user_id == setup.user_id)
    )
    assert opening_count == 0


async def test_open_unavailable_and_unknown_packs(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)

    expired = await client.post(
        f"{PACKS_URL}/{setup.expired.id}/open",
        headers=_open_headers(setup.headers, "expired-pack"),
    )
    assert expired.status_code == 409
    assert expired.json()["error"]["code"] == "PACK_UNAVAILABLE"

    inactive = await client.post(
        f"{PACKS_URL}/{setup.inactive.id}/open",
        headers=_open_headers(setup.headers, "inactive-pack"),
    )
    assert inactive.status_code == 409

    missing = await client.post(
        f"{PACKS_URL}/{uuid4()}/open",
        headers=_open_headers(setup.headers, "missing-pack"),
    )
    assert missing.status_code == 404


async def test_guaranteed_rarity_is_enforced(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    setup = await _setup_packs(client, db_session)
    monkeypatch.setattr(pack_service.secrets, "randbelow", lambda _: 0)

    response = await client.post(
        f"{PACKS_URL}/{setup.starter.id}/open",
        headers=_open_headers(setup.headers, "guaranteed-pack"),
    )

    assert response.status_code == 200
    rarities = sorted(
        card["card"]["rarity"] for card in response.json()["data"]["cards"]
    )
    assert rarities == ["common", "common", "rare"]


async def test_idempotency_key_cannot_be_reused_for_other_pack(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)
    headers = _open_headers(setup.headers, "shared-key")

    first = await client.post(
        f"{PACKS_URL}/{setup.starter.id}/open", headers=headers
    )
    assert first.status_code == 200

    second = await client.post(
        f"{PACKS_URL}/{setup.premium.id}/open", headers=headers
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "CONFLICT"


async def test_pack_history(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)
    opening = await client.post(
        f"{PACKS_URL}/{setup.starter.id}/open",
        headers=_open_headers(setup.headers, "history-pack"),
    )
    assert opening.status_code == 200

    response = await client.get(HISTORY_URL, headers=setup.headers)

    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total"] == 1
    item = body["data"][0]
    assert item["id"] == opening.json()["data"]["opening_id"]
    assert item["pack_name"] == "Starter"
    assert item["coins_spent"] == 300
    assert item["balance_after"] == 700
    assert len(item["cards"]) == 3

    unauthenticated = await client.get(HISTORY_URL)
    assert unauthenticated.status_code == 401


async def test_concurrent_open_same_key_applied_once(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)

    async def do_open():
        async with SessionFactory() as session:
            return await pack_service.open_pack(
                session,
                user_id=setup.user_id,
                pack_id=setup.starter.id,
                idempotency_key="concurrent-pack",
            )

    first, second = await asyncio.gather(do_open(), do_open())

    assert first.opening_id == second.opening_id

    async with SessionFactory() as session:
        opening_count = await session.scalar(
            select(func.count())
            .select_from(PackOpening)
            .where(PackOpening.user_id == setup.user_id)
        )
        user_card_count = await session.scalar(
            select(func.count())
            .select_from(UserCard)
            .where(UserCard.user_id == setup.user_id)
        )
        wallet = await economy_repo.get_wallet(session, setup.user_id)
        assert opening_count == 1
        assert user_card_count == 3
        assert wallet is not None
        assert wallet.balance == 700


async def test_open_pack_rollback_on_error(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    setup = await _setup_packs(client, db_session)

    async def boom(db, **values):
        raise RuntimeError("opening persistence failed")

    monkeypatch.setattr(pack_service, "_create_opening", boom)

    with pytest.raises(RuntimeError):
        await pack_service.open_pack(
            db_session,
            user_id=setup.user_id,
            pack_id=setup.starter.id,
            idempotency_key="rollback-key",
        )

    await db_session.rollback()

    wallet = await economy_repo.get_wallet(db_session, setup.user_id)
    opening_count = await db_session.scalar(
        select(func.count())
        .select_from(PackOpening)
        .where(PackOpening.user_id == setup.user_id)
    )
    user_card_count = await db_session.scalar(
        select(func.count())
        .select_from(UserCard)
        .where(UserCard.user_id == setup.user_id)
    )
    transaction_count = await db_session.scalar(
        select(func.count())
        .select_from(WalletTransaction)
        .where(
            WalletTransaction.user_id == setup.user_id,
            WalletTransaction.type == WalletTransactionType.PACK_PURCHASE.value,
        )
    )

    assert wallet is not None
    assert wallet.balance == settings.starting_coins
    assert opening_count == 0
    assert user_card_count == 0
    assert transaction_count == 0


async def test_seed_packs_is_idempotent(db_session: AsyncSession) -> None:
    await seed_demo_packs(db_session)
    packs_after_first = await db_session.scalar(
        select(func.count()).select_from(Pack)
    )
    probabilities_after_first = await db_session.scalar(
        select(func.count()).select_from(PackRarityProbability)
    )

    await seed_demo_packs(db_session)
    packs_after_second = await db_session.scalar(
        select(func.count()).select_from(Pack)
    )
    probabilities_after_second = await db_session.scalar(
        select(func.count()).select_from(PackRarityProbability)
    )

    assert packs_after_first == packs_after_second == len(DEMO_PACKS)
    assert probabilities_after_first == probabilities_after_second

    packs = (
        (
            await db_session.execute(
                select(Pack).order_by(Pack.code)
            )
        )
        .scalars()
        .all()
    )
    for pack in packs:
        probabilities = (
            (
                await db_session.execute(
                    select(PackRarityProbability).where(
                        PackRarityProbability.pack_id == pack.id
                    )
                )
            )
            .scalars()
            .all()
        )
        total = sum(
            (item.probability for item in probabilities), Decimal("0")
        )
        assert total == Decimal("100.00")

async def test_min_rarity_floor_is_enforced(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    setup = await _setup_packs(client, db_session)
    await _make_pack(
        db_session,
        code="floored",
        price=100,
        cards_count=2,
        probabilities=[("common", "100.00", False)],
        min_rarity="rare",
    )
    await db_session.commit()
    pack = await db_session.scalar(select(Pack).where(Pack.code == "floored"))
    assert pack is not None
    monkeypatch.setattr(pack_service.secrets, "randbelow", lambda _: 0)

    response = await client.post(
        f"{PACKS_URL}/{pack.id}/open",
        headers=_open_headers(setup.headers, "floored-pack"),
    )

    assert response.status_code == 200
    rarities = [card["card"]["rarity"] for card in response.json()["data"]["cards"]]
    assert rarities == ["rare", "rare"]


async def test_purchase_limit_is_enforced(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)
    pack = await _make_pack(
        db_session,
        code="limited",
        price=100,
        cards_count=1,
        probabilities=[("common", "100.00", False)],
        purchase_limit_per_user=1,
        purchase_limit_period="daily",
    )
    await db_session.commit()

    first = await client.post(
        f"{PACKS_URL}/{pack.id}/open",
        headers=_open_headers(setup.headers, "limited-1"),
    )
    second = await client.post(
        f"{PACKS_URL}/{pack.id}/open",
        headers=_open_headers(setup.headers, "limited-2"),
    )

    assert first.status_code == 200
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "PACK_PURCHASE_LIMIT"
    assert second.json()["error"]["details"]["limit"] == 1


async def test_walkout_is_decided_by_server(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_packs(client, db_session)
    pack = await _make_pack(
        db_session,
        code="walkout",
        price=100,
        cards_count=1,
        probabilities=[("world_class", "100.00", False)],
        category="epic",
        walkout_min_rarity="world_class",
        walkout_min_overall=95,
    )
    await db_session.commit()

    response = await client.post(
        f"{PACKS_URL}/{pack.id}/open",
        headers=_open_headers(setup.headers, "walkout-pack"),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["walkout"] is True
    assert data["walkout_reason"] == "rarity"
    assert data["top_rarity"] == "world_class"
    assert data["walkout_card_id"] == data["cards"][0]["id"]
    assert data["pack_category"] == "epic"
    assert data["min_rarity"] is None

    history = await client.get(HISTORY_URL, headers=setup.headers)
    assert history.status_code == 200
    item = history.json()["data"][0]
    assert item["walkout"] is True
    assert item["top_rarity"] == "world_class"


async def test_pack_read_exposes_category_and_limits(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _setup_packs(client, db_session)
    pack = await _make_pack(
        db_session,
        code="configured",
        price=500,
        cards_count=5,
        probabilities=[("rare", "100.00", False)],
        category="gold",
        min_rarity="rare",
        purchase_limit_per_user=3,
        purchase_limit_period="weekly",
        walkout_min_rarity="icon",
        walkout_min_overall=90,
    )
    await db_session.commit()

    response = await client.get(f"{PACKS_URL}/{pack.id}")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["category"] == "gold"
    assert data["min_rarity"] == "rare"
    assert data["purchase_limit_per_user"] == 3
    assert data["purchase_limit_period"] == "weekly"
    assert data["walkout_min_rarity"] == "icon"
    assert data["walkout_min_overall"] == 90
