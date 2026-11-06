from uuid import uuid4

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.cards.models import PlayerCard
from app.modules.players.models import PlayerCatalog
from scripts.seed_players import seed_demo_data
from tests.factories import (
    create_card,
    create_career_entry,
    create_fact,
    create_player,
)

API = settings.api_v1_prefix
PLAYERS_URL = f"{API}/players"


async def _create_three_players(
    db: AsyncSession,
) -> tuple[PlayerCatalog, PlayerCatalog, PlayerCatalog]:
    alpha = await create_player(
        db,
        external_id="ext-alpha",
        full_name="Alpha Player",
        short_name="A. Player",
        nationality="Argentina",
        primary_position="ST",
        secondary_positions=["CF", "LW"],
        current_club="Club A",
        league="League One",
    )
    beta = await create_player(
        db,
        external_id="ext-beta",
        full_name="Beta Mid",
        short_name="B. Mid",
        nationality="Spain",
        primary_position="CM",
        current_club="Club B",
        league="League Two",
    )
    gamma = await create_player(
        db,
        external_id="ext-gamma",
        full_name="Gamma Defender",
        short_name="G. Defender",
        nationality="Argentina",
        primary_position="CB",
        current_club="Club A",
        league="League One",
    )

    await create_card(
        db, alpha, card_name="Alpha Rare", rarity="rare", overall_rating=82
    )
    await create_card(
        db, beta, card_name="Beta Special", rarity="special", overall_rating=88
    )
    await create_card(
        db, gamma, card_name="Gamma Common", rarity="common", overall_rating=70
    )
    await db.commit()
    return alpha, beta, gamma


async def test_players_list_and_filters(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _create_three_players(db_session)

    all_players = await client.get(PLAYERS_URL)
    assert all_players.status_code == 200
    body = all_players.json()
    assert len(body["data"]) == 3
    assert body["meta"]["total"] == 3
    assert body["meta"]["page"] == 1
    assert body["meta"]["limit"] == 20
    assert body["meta"]["total_pages"] == 1

    by_name = await client.get(PLAYERS_URL, params={"name": "alp"})
    assert [item["full_name"] for item in by_name.json()["data"]] == ["Alpha Player"]

    by_position = await client.get(PLAYERS_URL, params={"position": "CM"})
    assert [item["full_name"] for item in by_position.json()["data"]] == ["Beta Mid"]

    by_secondary = await client.get(PLAYERS_URL, params={"position": "CF"})
    assert [item["full_name"] for item in by_secondary.json()["data"]] == [
        "Alpha Player"
    ]

    by_country = await client.get(
        PLAYERS_URL, params={"nationality": "Argentina"}
    )
    assert by_country.json()["meta"]["total"] == 2

    by_club = await client.get(PLAYERS_URL, params={"club": "Club A"})
    assert by_club.json()["meta"]["total"] == 2

    by_league = await client.get(PLAYERS_URL, params={"league": "League One"})
    assert by_league.json()["meta"]["total"] == 2

    by_min_rating = await client.get(PLAYERS_URL, params={"min_rating": 80})
    assert by_min_rating.json()["meta"]["total"] == 2

    by_max_rating = await client.get(PLAYERS_URL, params={"max_rating": 75})
    assert [item["full_name"] for item in by_max_rating.json()["data"]] == [
        "Gamma Defender"
    ]

    by_rarity = await client.get(PLAYERS_URL, params={"rarity": "special"})
    assert [item["full_name"] for item in by_rarity.json()["data"]] == ["Beta Mid"]


async def test_players_filter_validation(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _create_three_players(db_session)

    bad_range = await client.get(
        PLAYERS_URL, params={"min_rating": 90, "max_rating": 80}
    )
    assert bad_range.status_code == 400

    bad_position = await client.get(PLAYERS_URL, params={"position": "ZZ"})
    assert bad_position.status_code == 400

    bad_rarity = await client.get(PLAYERS_URL, params={"rarity": "mythic"})
    assert bad_rarity.status_code == 422


async def test_players_pagination(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _create_three_players(db_session)

    first_page = await client.get(PLAYERS_URL, params={"page": 1, "limit": 2})
    body = first_page.json()
    assert len(body["data"]) == 2
    assert body["meta"] == {
        "page": 1,
        "limit": 2,
        "total": 3,
        "total_pages": 2,
    }

    second_page = await client.get(PLAYERS_URL, params={"page": 2, "limit": 2})
    assert len(second_page.json()["data"]) == 1

    empty_page = await client.get(PLAYERS_URL, params={"page": 4, "limit": 2})
    assert empty_page.json()["data"] == []


async def test_player_detail_with_career_and_facts(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    alpha, _, _ = await _create_three_players(db_session)
    await create_career_entry(
        db_session,
        alpha,
        team_name="Atletico Norte",
        trophies=["Demo Cup 2021"],
    )
    await create_fact(
        db_session, alpha, text="Scored a hat-trick in the demo final."
    )
    await db_session.commit()

    response = await client.get(f"{PLAYERS_URL}/{alpha.id}")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["full_name"] == "Alpha Player"
    assert "external_id" not in data
    assert len(data["career"]) == 1
    assert data["career"][0]["team_name"] == "Atletico Norte"
    assert data["career"][0]["trophies"] == ["Demo Cup 2021"]
    assert len(data["facts"]) == 1
    assert data["facts"][0]["source"] == "test-seed"


async def test_player_detail_not_found(client: AsyncClient) -> None:
    response = await client.get(f"{PLAYERS_URL}/{uuid4()}")

    assert response.status_code == 404


async def test_player_cards_only_active(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    alpha, _, _ = await _create_three_players(db_session)
    await create_card(
        db_session,
        alpha,
        card_name="Alpha Inactive",
        rarity="legend",
        overall_rating=99,
        is_active=False,
    )
    await db_session.commit()

    response = await client.get(f"{PLAYERS_URL}/{alpha.id}/cards")

    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data) == 1
    assert data[0]["card_name"] == "Alpha Rare"
    assert data[0]["overall_rating"] == 82

    missing = await client.get(f"{PLAYERS_URL}/{uuid4()}/cards")
    assert missing.status_code == 404


async def test_player_dictionaries(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _create_three_players(db_session)
    await create_player(
        db_session,
        external_id="ext-ghost",
        full_name="Ghost Player",
        short_name="G. Ghost",
        nationality="France",
        primary_position="GK",
        current_club="Ghost Club",
        league="Ghost League",
        is_active=False,
    )
    await db_session.commit()

    positions = await client.get(f"{PLAYERS_URL}/positions")
    assert positions.status_code == 200
    assert "GK" in positions.json()["data"]
    assert "ST" in positions.json()["data"]

    nationalities = await client.get(f"{PLAYERS_URL}/nationalities")
    assert nationalities.json()["data"] == ["Argentina", "Spain"]

    clubs = await client.get(f"{PLAYERS_URL}/clubs")
    assert clubs.json()["data"] == ["Club A", "Club B"]

    leagues = await client.get(f"{PLAYERS_URL}/leagues")
    assert leagues.json()["data"] == ["League One", "League Two"]


async def test_seed_demo_data_is_idempotent(db_session: AsyncSession) -> None:
    await seed_demo_data(db_session)
    players_after_first = await db_session.scalar(
        select(func.count()).select_from(PlayerCatalog)
    )
    cards_after_first = await db_session.scalar(
        select(func.count()).select_from(PlayerCard)
    )
    rarities = set(
        (
            await db_session.execute(select(PlayerCard.rarity).distinct())
        )
        .scalars()
        .all()
    )

    await seed_demo_data(db_session)
    players_after_second = await db_session.scalar(
        select(func.count()).select_from(PlayerCatalog)
    )
    cards_after_second = await db_session.scalar(
        select(func.count()).select_from(PlayerCard)
    )

    assert players_after_first == players_after_second == 40
    assert cards_after_first == cards_after_second == 77
    assert rarities == {
        "common",
        "rare",
        "special",
        "world_class",
        "icon",
        "legend",
    }
