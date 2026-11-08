from datetime import date
from uuid import uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from tests.factories import create_card, create_player

API = settings.api_v1_prefix
CARDS_URL = f"{API}/cards"


async def _setup_cards(db: AsyncSession):
    alpha = await create_player(
        db,
        external_id="card-alpha",
        full_name="Alpha Player",
        short_name="A. Player",
        nationality="Argentina",
        primary_position="ST",
        current_club="Club A",
        league="League One",
    )
    beta = await create_player(
        db,
        external_id="card-beta",
        full_name="Beta Mid",
        short_name="B. Mid",
        nationality="Spain",
        primary_position="CM",
        current_club="Club B",
        league="League Two",
    )
    gamma = await create_player(
        db,
        external_id="card-gamma",
        full_name="Gamma Defender",
        short_name="G. Defender",
        nationality="Argentina",
        primary_position="CB",
        current_club="Club A",
        league="League One",
    )

    alpha_card = await create_card(
        db, alpha, card_name="Alpha Rare", rarity="rare", overall_rating=82
    )
    beta_card = await create_card(
        db, beta, card_name="Beta Special", rarity="special", overall_rating=88
    )
    gamma_card = await create_card(
        db, gamma, card_name="Gamma Common", rarity="common", overall_rating=70
    )
    await db.commit()
    return alpha, beta, gamma, alpha_card, beta_card, gamma_card


async def test_cards_list_and_sorting(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _setup_cards(db_session)

    response = await client.get(CARDS_URL)

    assert response.status_code == 200
    body = response.json()
    assert [card["overall_rating"] for card in body["data"]] == [88, 82, 70]
    assert body["meta"]["total"] == 3

    descending_names = [card["player_full_name"] for card in body["data"]]
    assert descending_names == ["Beta Mid", "Alpha Player", "Gamma Defender"]

    ascending = await client.get(CARDS_URL, params={"sort": "rating_asc"})
    assert [card["overall_rating"] for card in ascending.json()["data"]] == [
        70,
        82,
        88,
    ]

    by_name = await client.get(CARDS_URL, params={"sort": "name_asc"})
    assert [card["player_full_name"] for card in by_name.json()["data"]] == [
        "Alpha Player",
        "Beta Mid",
        "Gamma Defender",
    ]


async def test_cards_filters(client: AsyncClient, db_session: AsyncSession) -> None:
    await _setup_cards(db_session)

    by_search = await client.get(CARDS_URL, params={"search": "beta"})
    assert [card["card_name"] for card in by_search.json()["data"]] == [
        "Beta Special"
    ]

    by_position = await client.get(CARDS_URL, params={"position": "ST"})
    assert [card["card_name"] for card in by_position.json()["data"]] == [
        "Alpha Rare"
    ]

    by_nationality = await client.get(CARDS_URL, params={"nationality": "Spain"})
    assert by_nationality.json()["meta"]["total"] == 1

    by_club = await client.get(CARDS_URL, params={"club": "Club A"})
    assert by_club.json()["meta"]["total"] == 2

    by_league = await client.get(CARDS_URL, params={"league": "League Two"})
    assert by_league.json()["meta"]["total"] == 1

    by_rarity = await client.get(CARDS_URL, params={"rarity": "rare"})
    assert [card["card_name"] for card in by_rarity.json()["data"]] == [
        "Alpha Rare"
    ]

    by_min = await client.get(CARDS_URL, params={"min_rating": 85})
    assert by_min.json()["meta"]["total"] == 1

    by_max = await client.get(CARDS_URL, params={"max_rating": 75})
    assert [card["card_name"] for card in by_max.json()["data"]] == [
        "Gamma Common"
    ]


async def test_card_detail_contains_player(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, _, _, alpha_card, _, _ = await _setup_cards(db_session)

    response = await client.get(f"{CARDS_URL}/{alpha_card.id}")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["card_name"] == "Alpha Rare"
    assert data["rarity"] == "rare"
    assert data["overall_rating"] == 82
    assert data["player"]["full_name"] == "Alpha Player"
    assert data["player"]["primary_position"] == "ST"


async def test_card_keeps_historical_identity_snapshot(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    player = await create_player(
        db_session,
        external_id="snapshot-player",
        nationality="Argentina",
        current_club="Club A",
        league="League One",
    )
    card = await create_card(
        db_session,
        player,
        card_name="Snapshot Card",
        club_name="Historical Club",
        league_name="Historical League",
        nationality_name="Argentina",
        nationality_code="AR",
        release_date=date(2026, 9, 25),
    )
    await db_session.commit()

    player.current_club = "Transfer United"
    player.league = "New League"
    await db_session.commit()

    response = await client.get(f"{CARDS_URL}/{card.id}")
    data = response.json()["data"]

    assert data["club"] == "Historical Club"
    assert data["league"] == "Historical League"
    assert data["nationality"] == "Argentina"
    assert data["nationality_code"] == "AR"
    assert data["release_date"] == "2026-09-25"


async def test_cards_compare_endpoint(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, _, _, alpha_card, beta_card, _ = await _setup_cards(db_session)

    response = await client.get(
        f"{CARDS_URL}/compare",
        params={"card_a": str(alpha_card.id), "card_b": str(beta_card.id)},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["card_a"]["id"] == str(alpha_card.id)
    assert data["card_b"]["id"] == str(beta_card.id)
    assert data["overall_delta"] == 82 - 88
    labels = {entry["label"] for entry in data["stat_deltas"]}
    assert labels == {"PAC", "SHO", "PAS", "DRI", "DEF", "PHY", "OVR"}


async def test_cards_compare_not_found(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    _, _, _, alpha_card, _, _ = await _setup_cards(db_session)

    response = await client.get(
        f"{CARDS_URL}/compare",
        params={"card_a": str(alpha_card.id), "card_b": str(uuid4())},
    )

    assert response.status_code == 404


async def test_card_detail_not_found(client: AsyncClient) -> None:
    response = await client.get(f"{CARDS_URL}/{uuid4()}")

    assert response.status_code == 404


async def test_inactive_cards_hidden_from_list_but_readable(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    alpha, _, _, _, _, _ = await _setup_cards(db_session)
    inactive = await create_card(
        db_session,
        alpha,
        card_name="Alpha Inactive",
        rarity="legend",
        overall_rating=99,
        is_active=False,
    )
    await db_session.commit()

    listed = await client.get(CARDS_URL, params={"limit": 100})
    ids = {card["id"] for card in listed.json()["data"]}
    assert str(inactive.id) not in ids

    detail = await client.get(f"{CARDS_URL}/{inactive.id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["is_active"] is False


async def test_cards_validation(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _setup_cards(db_session)

    bad_range = await client.get(
        CARDS_URL, params={"min_rating": 90, "max_rating": 80}
    )
    assert bad_range.status_code == 400

    bad_position = await client.get(CARDS_URL, params={"position": "ZZ"})
    assert bad_position.status_code == 400

    bad_rarity = await client.get(CARDS_URL, params={"rarity": "mythic"})
    assert bad_rarity.status_code == 422

    bad_sort = await client.get(CARDS_URL, params={"sort": "unknown"})
    assert bad_sort.status_code == 422
