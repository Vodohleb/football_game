from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.players.models import PlayerCatalog
from tests.factories import (
    create_card,
    create_player,
    create_user_card,
)

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
COLLECTION_URL = f"{API}/users/me/cards"
PASSWORD = "Password123"


@dataclass
class CollectionSetup:
    headers_a: dict[str, str]
    headers_b: dict[str, str]
    user_a_id: UUID
    user_b_id: UUID
    alpha: PlayerCatalog
    beta: PlayerCatalog
    card_a: PlayerCard
    card_b: PlayerCard
    uc_a1: UserCard
    uc_a2: UserCard
    uc_a3: UserCard
    uc_b1: UserCard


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


async def _setup_collection(
    client: AsyncClient, db: AsyncSession
) -> CollectionSetup:
    headers_a, user_a_id = await _register(
        client, "collector-a@example.com", "collector_a"
    )
    headers_b, user_b_id = await _register(
        client, "collector-b@example.com", "collector_b"
    )

    alpha = await create_player(
        db,
        external_id="collection-alpha",
        full_name="Alpha Player",
        short_name="A. Player",
        nationality="Argentina",
        primary_position="ST",
        current_club="Club A",
        league="League One",
    )
    beta = await create_player(
        db,
        external_id="collection-beta",
        full_name="Beta Mid",
        short_name="B. Mid",
        nationality="Spain",
        primary_position="CM",
        current_club="Club B",
        league="League Two",
    )
    card_a = await create_card(
        db, alpha, card_name="Alpha Rare", rarity="rare", overall_rating=82
    )
    card_b = await create_card(
        db, beta, card_name="Beta Special", rarity="special", overall_rating=88
    )

    uc_a1 = await create_user_card(
        db,
        user_a_id,
        card_a,
        acquired_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    uc_a2 = await create_user_card(
        db,
        user_a_id,
        card_a,
        acquired_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    uc_a3 = await create_user_card(
        db,
        user_a_id,
        card_b,
        acquired_at=datetime(2026, 1, 3, tzinfo=UTC),
    )
    uc_b1 = await create_user_card(
        db,
        user_b_id,
        card_a,
        acquired_at=datetime(2026, 1, 4, tzinfo=UTC),
    )
    await db.commit()

    return CollectionSetup(
        headers_a=headers_a,
        headers_b=headers_b,
        user_a_id=user_a_id,
        user_b_id=user_b_id,
        alpha=alpha,
        beta=beta,
        card_a=card_a,
        card_b=card_b,
        uc_a1=uc_a1,
        uc_a2=uc_a2,
        uc_a3=uc_a3,
        uc_b1=uc_b1,
    )


async def test_collection_list_and_pagination(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)

    response = await client.get(COLLECTION_URL, headers=setup.headers_a)

    assert response.status_code == 200
    body = response.json()
    assert body["meta"] == {
        "page": 1,
        "limit": 20,
        "total": 3,
        "total_pages": 1,
    }
    assert [item["card"]["overall_rating"] for item in body["data"]] == [
        88,
        82,
        82,
    ]
    first = body["data"][0]
    assert first["card"]["card_name"] == "Beta Special"
    assert first["card"]["player_name"] == "B. Mid"
    assert first["acquired_from"] == "pack"

    first_page = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"page": 1, "limit": 2},
    )
    assert len(first_page.json()["data"]) == 2
    assert first_page.json()["meta"]["total_pages"] == 2

    second_page = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"page": 2, "limit": 2},
    )
    assert len(second_page.json()["data"]) == 1


async def test_collection_sorting(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)

    acquired = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"sort": "acquired_desc"},
    )
    acquired_ids = [item["id"] for item in acquired.json()["data"]]
    assert acquired_ids == [
        str(setup.uc_a3.id),
        str(setup.uc_a2.id),
        str(setup.uc_a1.id),
    ]

    ascending = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"sort": "rating_asc"},
    )
    assert [item["card"]["overall_rating"] for item in ascending.json()["data"]] == [
        82,
        82,
        88,
    ]

    by_name = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"sort": "name_asc"},
    )
    assert [item["card"]["player_name"] for item in by_name.json()["data"]] == [
        "A. Player",
        "A. Player",
        "B. Mid",
    ]


async def test_collection_filters(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)

    by_card_name = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"search": "alpha rare"},
    )
    assert by_card_name.json()["meta"]["total"] == 2

    by_player_name = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"search": "beta"},
    )
    assert by_player_name.json()["meta"]["total"] == 1

    by_position = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"position": "CM"},
    )
    assert by_position.json()["meta"]["total"] == 1

    by_country = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"nationality": "Spain"},
    )
    assert by_country.json()["meta"]["total"] == 1

    by_club = await client.get(
        COLLECTION_URL, headers=setup.headers_a, params={"club": "Club B"}
    )
    assert by_club.json()["meta"]["total"] == 1

    by_rarity = await client.get(
        COLLECTION_URL, headers=setup.headers_a, params={"rarity": "rare"}
    )
    assert by_rarity.json()["meta"]["total"] == 2

    by_min = await client.get(
        COLLECTION_URL, headers=setup.headers_a, params={"min_rating": 85}
    )
    assert by_min.json()["meta"]["total"] == 1

    by_max = await client.get(
        COLLECTION_URL, headers=setup.headers_a, params={"max_rating": 85}
    )
    assert by_max.json()["meta"]["total"] == 2


async def test_collection_validation(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)

    bad_range = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"min_rating": 90, "max_rating": 80},
    )
    assert bad_range.status_code == 400

    bad_position = await client.get(
        COLLECTION_URL, headers=setup.headers_a, params={"position": "ZZ"}
    )
    assert bad_position.status_code == 400

    bad_rarity = await client.get(
        COLLECTION_URL, headers=setup.headers_a, params={"rarity": "mythic"}
    )
    assert bad_rarity.status_code == 422

    bad_sort = await client.get(
        COLLECTION_URL, headers=setup.headers_a, params={"sort": "unknown"}
    )
    assert bad_sort.status_code == 422


async def test_collection_requires_auth(client: AsyncClient) -> None:
    response = await client.get(COLLECTION_URL)

    assert response.status_code == 401


async def test_collection_ownership(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)

    own = await client.get(
        f"{COLLECTION_URL}/{setup.uc_a1.id}", headers=setup.headers_a
    )
    assert own.status_code == 200
    assert own.json()["data"]["card"]["card_name"] == "Alpha Rare"

    foreign = await client.get(
        f"{COLLECTION_URL}/{setup.uc_b1.id}", headers=setup.headers_a
    )
    assert foreign.status_code == 404

    missing = await client.get(
        f"{COLLECTION_URL}/{uuid4()}", headers=setup.headers_a
    )
    assert missing.status_code == 404


async def test_collection_duplicates(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)

    response = await client.get(
        f"{COLLECTION_URL}/duplicates", headers=setup.headers_a
    )

    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total"] == 1
    assert len(body["data"]) == 1
    group = body["data"][0]
    assert group["card"]["id"] == str(setup.card_a.id)
    assert group["count"] == 2
    assert {instance["id"] for instance in group["instances"]} == {
        str(setup.uc_a1.id),
        str(setup.uc_a2.id),
    }

    other_user = await client.get(
        f"{COLLECTION_URL}/duplicates", headers=setup.headers_b
    )
    assert other_user.json()["meta"]["total"] == 0
    assert other_user.json()["data"] == []


async def test_inactive_instances(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)
    inactive = await create_user_card(
        db_session,
        setup.user_a_id,
        setup.card_a,
        acquired_at=datetime(2026, 1, 5, tzinfo=UTC),
        is_active=False,
    )
    await db_session.commit()

    listed = await client.get(COLLECTION_URL, headers=setup.headers_a)
    assert listed.json()["meta"]["total"] == 3

    detail = await client.get(
        f"{COLLECTION_URL}/{inactive.id}", headers=setup.headers_a
    )
    assert detail.status_code == 200
    assert detail.json()["data"]["is_active"] is False

    duplicates = await client.get(
        f"{COLLECTION_URL}/duplicates", headers=setup.headers_a
    )
    assert duplicates.json()["data"][0]["count"] == 2


async def test_archived_card_type_still_in_collection(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)
    setup.card_b.is_active = False
    await db_session.commit()

    response = await client.get(COLLECTION_URL, headers=setup.headers_a)

    card_ids = {item["card"]["id"] for item in response.json()["data"]}
    assert str(setup.card_b.id) in card_ids


async def test_starter_cards_granted_on_registration(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    player = await create_player(
        db_session,
        external_id="starter-player",
        full_name="Starter Player",
        short_name="S. Player",
    )
    card = await create_card(
        db_session,
        player,
        card_name="Starter Common",
        rarity="common",
        overall_rating=70,
    )
    await db_session.commit()

    headers, _ = await _register(client, "starter@example.com", "starter_user")
    response = await client.get(COLLECTION_URL, headers=headers)

    data = response.json()["data"]
    assert len(data) == 1
    assert data[0]["card"]["id"] == str(card.id)
    assert data[0]["acquired_from"] == "starter"


async def test_collection_supports_rarity_and_position_sorting(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)

    rarity_desc = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"sort": "rarity_desc"},
    )
    assert rarity_desc.status_code == 200
    assert rarity_desc.json()["data"][0]["card"]["card_name"] == "Beta Special"

    rarity_asc = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"sort": "rarity_asc"},
    )
    assert rarity_asc.json()["data"][0]["card"]["card_name"] == "Alpha Rare"

    position_asc = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"sort": "position_asc"},
    )
    positions = [
        item["card"]["position"] for item in position_asc.json()["data"]
    ]
    assert positions == sorted(positions)


async def test_card_position_override_is_used_for_filtering_and_read(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)
    setup.card_a.position = "CB"
    await db_session.commit()

    filtered = await client.get(
        COLLECTION_URL,
        headers=setup.headers_a,
        params={"position": "CB"},
    )
    assert filtered.status_code == 200
    assert filtered.json()["meta"]["total"] == 2
    assert filtered.json()["data"][0]["card"]["position"] == "CB"

    card_detail = await client.get(
        f"{API}/cards/{setup.card_a.id}"
    )
    assert card_detail.status_code == 200
    assert card_detail.json()["data"]["position"] == "CB"
    assert card_detail.json()["data"]["player"]["card_position"] == "CB"


async def test_collection_summary(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_collection(client, db_session)

    response = await client.get(
        f"{COLLECTION_URL}/summary", headers=setup.headers_a
    )

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["total_cards"] == 3
    assert body["unique_cards"] == 2
    assert body["duplicate_cards"] == 1
    assert body["best_rating"] == 88
    assert body["average_rating"] == 84.0
    assert body["by_rarity"] == {"rare": 2, "special": 1}
    assert body["best_card"]["id"] == str(setup.uc_a3.id)
    assert body["best_card"]["card"]["photo_url"] is None
