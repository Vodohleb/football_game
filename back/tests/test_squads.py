from dataclasses import dataclass
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import FOOTBALL_POSITIONS
from app.modules.cards.models import PlayerCard, UserCard
from tests.factories import create_card, create_player, create_user_card

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
SQUADS_URL = f"{API}/users/me/squads"
FORMATIONS_URL = f"{API}/formations"
PASSWORD = "Password123"


@dataclass
class SquadSetup:
    headers: dict[str, str]
    user_id: UUID
    gk: UserCard
    gk2: UserCard
    cb: UserCard
    cm: UserCard
    st: UserCard
    st_duplicate: UserCard
    lw: UserCard
    cdm: UserCard
    cam: UserCard


async def _register(
    client: AsyncClient,
    email: str = "squad@example.com",
    username: str = "squad_user",
) -> tuple[dict[str, str], UUID]:
    response = await client.post(
        REGISTER_URL,
        json={"email": email, "username": username, "password": PASSWORD},
    )
    assert response.status_code == 201
    data = response.json()["data"]
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}
    return headers, UUID(data["user"]["id"])


async def _make_card(
    db: AsyncSession,
    *,
    external_id: str,
    name: str,
    position: str,
    overall: int,
    secondary: list[str] | None = None,
) -> PlayerCard:
    player = await create_player(
        db,
        external_id=external_id,
        full_name=name,
        short_name=name,
        primary_position=position,
        secondary_positions=secondary or [],
    )
    return await create_card(
        db,
        player,
        card_name=f"{name} Card",
        rarity="common",
        overall_rating=overall,
    )


async def _setup_squad(
    client: AsyncClient, db: AsyncSession
) -> SquadSetup:
    headers, user_id = await _register(client)

    gk_card = await _make_card(
        db,
        external_id="squad-gk",
        name="Goalkeeper",
        position="GK",
        overall=80,
    )
    gk2_card = await _make_card(
        db,
        external_id="squad-gk2",
        name="Backup Keeper",
        position="GK",
        overall=75,
    )
    cb_card = await _make_card(
        db,
        external_id="squad-cb",
        name="Centre Back",
        position="CB",
        overall=82,
    )
    cm_card = await _make_card(
        db,
        external_id="squad-cm",
        name="Central Mid",
        position="CM",
        overall=85,
        secondary=["CAM"],
    )
    st_card = await _make_card(
        db,
        external_id="squad-st",
        name="Striker",
        position="ST",
        overall=88,
        secondary=["CF"],
    )
    lw_card = await _make_card(
        db,
        external_id="squad-lw",
        name="Left Wing",
        position="LW",
        overall=84,
    )
    cdm_card = await _make_card(
        db,
        external_id="squad-cdm",
        name="Defensive Mid",
        position="CDM",
        overall=79,
    )
    cam_card = await _make_card(
        db,
        external_id="squad-cam",
        name="Attacking Mid",
        position="CAM",
        overall=86,
        secondary=["CM"],
    )

    gk = await create_user_card(db, user_id, gk_card)
    gk2 = await create_user_card(db, user_id, gk2_card)
    cb = await create_user_card(db, user_id, cb_card)
    cm = await create_user_card(db, user_id, cm_card)
    st = await create_user_card(db, user_id, st_card)
    st_duplicate = await create_user_card(db, user_id, st_card)
    lw = await create_user_card(db, user_id, lw_card)
    cdm = await create_user_card(db, user_id, cdm_card)
    cam = await create_user_card(db, user_id, cam_card)
    await db.commit()

    return SquadSetup(
        headers=headers,
        user_id=user_id,
        gk=gk,
        gk2=gk2,
        cb=cb,
        cm=cm,
        st=st,
        st_duplicate=st_duplicate,
        lw=lw,
        cdm=cdm,
        cam=cam,
    )


async def _create_squad(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    name: str = "Main",
    formation: str = "4-3-3",
    is_active: bool = False,
) -> dict:
    response = await client.post(
        SQUADS_URL,
        headers=headers,
        json={"name": name, "formation": formation, "is_active": is_active},
    )
    assert response.status_code == 201
    return response.json()["data"]


def _players_payload(*items: tuple[str, UUID]) -> dict:
    return {
        "players": [
            {"slot_id": slot_id, "user_card_id": str(card_id)}
            for slot_id, card_id in items
        ]
    }


async def test_create_list_detail_and_empty_rating(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)

    squad = await _create_squad(client, setup.headers)

    assert squad["is_active"] is True
    assert squad["players"] == []
    assert squad["rating"] == 0.0
    assert squad["filled_slots"] == 0
    assert squad["total_slots"] == 11

    listed = await client.get(SQUADS_URL, headers=setup.headers)
    assert listed.status_code == 200
    summaries = listed.json()["data"]
    assert len(summaries) == 1
    assert summaries[0]["players_count"] == 0
    assert summaries[0]["is_active"] is True

    detail = await client.get(
        f"{SQUADS_URL}/{squad['id']}", headers=setup.headers
    )
    assert detail.status_code == 200
    assert detail.json()["data"]["name"] == "Main"

    rating = await client.get(
        f"{SQUADS_URL}/{squad['id']}/rating", headers=setup.headers
    )
    assert rating.json()["data"] == {
        "rating": 0.0,
        "filled_slots": 0,
        "total_slots": 11,
    }


async def test_replace_players_and_rating(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(client, setup.headers)
    url = f"{SQUADS_URL}/{squad['id']}/players"

    response = await client.put(
        url,
        headers=setup.headers,
        json=_players_payload(
            ("GK", setup.gk.id),
            ("CB1", setup.cb.id),
            ("CM1", setup.cm.id),
            ("ST", setup.st.id),
        ),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data["players"]) == 4
    assert data["filled_slots"] == 4
    assert data["total_slots"] == 11
    assert data["rating"] == 83.75
    assert [player["slot_id"] for player in data["players"]] == [
        "GK",
        "CB1",
        "CM1",
        "ST",
    ]
    assert data["players"][0]["card"]["overall_rating"] == 80

    rating = await client.get(
        f"{SQUADS_URL}/{squad['id']}/rating", headers=setup.headers
    )
    assert rating.json()["data"]["rating"] == 83.75
    assert rating.json()["data"]["filled_slots"] == 4

    listed = await client.get(SQUADS_URL, headers=setup.headers)
    assert listed.json()["data"][0]["players_count"] == 4


async def test_position_mismatch(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(client, setup.headers)

    response = await client.put(
        f"{SQUADS_URL}/{squad['id']}/players",
        headers=setup.headers,
        json=_players_payload(("GK", setup.st.id)),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "POSITION_MISMATCH"

    detail = await client.get(
        f"{SQUADS_URL}/{squad['id']}", headers=setup.headers
    )
    assert detail.json()["data"]["players"] == []


async def test_duplicate_slot_card_and_unknown_slot(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(client, setup.headers)
    url = f"{SQUADS_URL}/{squad['id']}/players"

    duplicate_slot = await client.put(
        url,
        headers=setup.headers,
        json=_players_payload(
            ("GK", setup.gk.id), ("GK", setup.gk2.id)
        ),
    )
    assert duplicate_slot.status_code == 400
    assert duplicate_slot.json()["error"]["code"] == "DUPLICATE_SLOT"

    duplicate_card = await client.put(
        url,
        headers=setup.headers,
        json=_players_payload(
            ("GK", setup.gk.id), ("CB1", setup.gk.id)
        ),
    )
    assert duplicate_card.status_code == 400
    assert duplicate_card.json()["error"]["code"] == "DUPLICATE_CARD"

    unknown_slot = await client.put(
        url,
        headers=setup.headers,
        json=_players_payload(("NOPE", setup.gk.id)),
    )
    assert unknown_slot.status_code == 400
    assert unknown_slot.json()["error"]["code"] == "UNKNOWN_SLOT"


async def test_same_player_cannot_be_used_twice(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(
        client, setup.headers, formation="4-4-2"
    )

    response = await client.put(
        f"{SQUADS_URL}/{squad['id']}/players",
        headers=setup.headers,
        json=_players_payload(
            ("ST1", setup.st.id), ("ST2", setup.st_duplicate.id)
        ),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SAME_PLAYER_TWICE"


async def test_foreign_and_inactive_cards_are_rejected(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(client, setup.headers)
    url = f"{SQUADS_URL}/{squad['id']}/players"

    other_headers, other_user_id = await _register(
        client, "other-squad@example.com", "other_squad"
    )
    other_player = await create_player(
        db_session,
        external_id="other-gk",
        full_name="Other Keeper",
        short_name="O. Keeper",
        primary_position="GK",
    )
    other_card = await create_card(
        db_session,
        other_player,
        card_name="Other Keeper Card",
        overall_rating=77,
    )
    foreign_user_card = await create_user_card(
        db_session, other_user_id, other_card
    )
    await db_session.commit()

    foreign = await client.put(
        url,
        headers=setup.headers,
        json=_players_payload(("GK", foreign_user_card.id)),
    )
    assert foreign.status_code == 404

    setup.gk.is_active = False
    await db_session.commit()

    inactive = await client.put(
        url,
        headers=setup.headers,
        json=_players_payload(("GK", setup.gk.id)),
    )
    assert inactive.status_code == 409
    assert inactive.json()["error"]["code"] == "CARD_INACTIVE"

    unauthenticated = await client.put(
        url,
        headers=other_headers,
        json=_players_payload(("GK", foreign_user_card.id)),
    )
    assert unauthenticated.status_code == 404


async def test_patch_slot_assign_replace_remove(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(client, setup.headers)
    base = f"{SQUADS_URL}/{squad['id']}/players"

    assigned = await client.patch(
        f"{base}/GK",
        headers=setup.headers,
        json={"user_card_id": str(setup.gk.id)},
    )
    assert assigned.status_code == 200
    assert len(assigned.json()["data"]["players"]) == 1

    replaced = await client.patch(
        f"{base}/GK",
        headers=setup.headers,
        json={"user_card_id": str(setup.gk2.id)},
    )
    assert replaced.status_code == 200
    players = replaced.json()["data"]["players"]
    assert len(players) == 1
    assert players[0]["user_card_id"] == str(setup.gk2.id)
    assert replaced.json()["data"]["rating"] == 75.0

    removed = await client.patch(
        f"{base}/GK",
        headers=setup.headers,
        json={"user_card_id": None},
    )
    assert removed.status_code == 200
    assert removed.json()["data"]["players"] == []

    unknown = await client.patch(
        f"{base}/NOPE",
        headers=setup.headers,
        json={"user_card_id": str(setup.gk.id)},
    )
    assert unknown.status_code == 400
    assert unknown.json()["error"]["code"] == "UNKNOWN_SLOT"

    mismatch = await client.patch(
        f"{base}/GK",
        headers=setup.headers,
        json={"user_card_id": str(setup.st.id)},
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["error"]["code"] == "POSITION_MISMATCH"


async def test_patch_slot_duplicate_player_and_card(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(
        client, setup.headers, formation="4-4-2"
    )
    base = f"{SQUADS_URL}/{squad['id']}/players"

    first = await client.patch(
        f"{base}/ST1",
        headers=setup.headers,
        json={"user_card_id": str(setup.st.id)},
    )
    assert first.status_code == 200

    duplicate_player = await client.patch(
        f"{base}/ST2",
        headers=setup.headers,
        json={"user_card_id": str(setup.st_duplicate.id)},
    )
    assert duplicate_player.status_code == 409
    assert duplicate_player.json()["error"]["code"] == "SAME_PLAYER_TWICE"

    duplicate_card = await client.patch(
        f"{base}/ST2",
        headers=setup.headers,
        json={"user_card_id": str(setup.st.id)},
    )
    assert duplicate_card.status_code == 409
    assert duplicate_card.json()["error"]["code"] == "DUPLICATE_CARD"


async def test_active_squad_behavior(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)

    first = await _create_squad(client, setup.headers, name="First")
    second = await _create_squad(
        client, setup.headers, name="Second", is_active=True
    )
    third = await _create_squad(client, setup.headers, name="Third")

    assert first["is_active"] is True
    assert second["is_active"] is True
    assert third["is_active"] is False

    listed = await client.get(SQUADS_URL, headers=setup.headers)
    by_name = {squad["name"]: squad for squad in listed.json()["data"]}
    assert by_name["First"]["is_active"] is False
    assert by_name["Second"]["is_active"] is True
    assert by_name["Third"]["is_active"] is False

    activated = await client.patch(
        f"{SQUADS_URL}/{third['id']}",
        headers=setup.headers,
        json={"is_active": True},
    )
    assert activated.status_code == 200
    assert activated.json()["data"]["is_active"] is True

    listed = await client.get(SQUADS_URL, headers=setup.headers)
    by_name = {squad["name"]: squad for squad in listed.json()["data"]}
    assert by_name["Second"]["is_active"] is False
    assert by_name["Third"]["is_active"] is True

    deactivated = await client.patch(
        f"{SQUADS_URL}/{third['id']}",
        headers=setup.headers,
        json={"is_active": False},
    )
    assert deactivated.json()["data"]["is_active"] is False


async def test_formation_change_locked_until_cleared(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(client, setup.headers)
    base = f"{SQUADS_URL}/{squad['id']}"

    await client.patch(
        f"{base}/players/GK",
        headers=setup.headers,
        json={"user_card_id": str(setup.gk.id)},
    )

    locked = await client.patch(
        base,
        headers=setup.headers,
        json={"formation": "4-2-3-1"},
    )
    assert locked.status_code == 409
    assert locked.json()["error"]["code"] == "SQUAD_FORMATION_LOCKED"

    cleared = await client.put(
        f"{base}/players", headers=setup.headers, json={"players": []}
    )
    assert cleared.status_code == 200

    changed = await client.patch(
        base,
        headers=setup.headers,
        json={"formation": "4-2-3-1", "name": "Renamed"},
    )
    assert changed.status_code == 200
    assert changed.json()["data"]["formation"] == "4-2-3-1"
    assert changed.json()["data"]["name"] == "Renamed"

    empty_patch = await client.patch(
        base, headers=setup.headers, json={}
    )
    assert empty_patch.status_code == 400


async def test_max_eleven_players(client: AsyncClient, db_session: AsyncSession) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(client, setup.headers)

    players = [
        {"slot_id": "GK", "user_card_id": str(uuid4())}
        for _ in range(12)
    ]
    response = await client.put(
        f"{SQUADS_URL}/{squad['id']}/players",
        headers=setup.headers,
        json={"players": players},
    )

    assert response.status_code == 422


async def test_invalid_formation_and_ownership(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup_squad(client, db_session)
    squad = await _create_squad(client, setup.headers)

    invalid = await client.post(
        SQUADS_URL,
        headers=setup.headers,
        json={"name": "Bad", "formation": "9-9-9"},
    )
    assert invalid.status_code == 422

    other_headers, _ = await _register(
        client, "squad-intruder@example.com", "squad_intruder"
    )

    get_foreign = await client.get(
        f"{SQUADS_URL}/{squad['id']}", headers=other_headers
    )
    assert get_foreign.status_code == 404

    patch_foreign = await client.patch(
        f"{SQUADS_URL}/{squad['id']}",
        headers=other_headers,
        json={"name": "Hacked"},
    )
    assert patch_foreign.status_code == 404

    delete_foreign = await client.delete(
        f"{SQUADS_URL}/{squad['id']}", headers=other_headers
    )
    assert delete_foreign.status_code == 404

    deleted = await client.delete(
        f"{SQUADS_URL}/{squad['id']}", headers=setup.headers
    )
    assert deleted.status_code == 200
    assert deleted.json()["data"]["message"] == "Squad deleted"

    missing = await client.get(
        f"{SQUADS_URL}/{squad['id']}", headers=setup.headers
    )
    assert missing.status_code == 404


async def test_formations_endpoint(client: AsyncClient) -> None:
    response = await client.get(FORMATIONS_URL)

    assert response.status_code == 200
    formations = response.json()["data"]
    assert {formation["code"] for formation in formations} == {
        "4-3-3",
        "4-2-3-1",
        "4-4-2",
        "3-5-2",
        "4-1-2-1-2",
        "3-4-3",
        "5-3-2",
    }
    for formation in formations:
        slots = formation["slots"]
        assert len(slots) == 11
        assert len({slot["slot_id"] for slot in slots}) == 11
        assert all(
            slot["position"] in FOOTBALL_POSITIONS for slot in slots
        )
