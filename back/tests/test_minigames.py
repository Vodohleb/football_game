import json
from datetime import date
from types import SimpleNamespace
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.games.minigames import higher_lower as higher_lower_module
from app.modules.games.minigames import penalty as penalty_module
from app.modules.games.minigames.common import answers_match, normalize_text
from app.modules.games.models import GameSession
from app.modules.players.models import PlayerCatalog
from tests.factories import create_card, create_game_type, create_player

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
GAMES_URL = f"{API}/games"
PASSWORD = "Password123"

MINI_CONFIG = {
    "minigame": True,
    "time_limit_seconds": 600,
    "max_score": 1000,
    "daily_attempts": 100,
}

CONTENT = [
    ("GK", "Argentina"),
    ("CB", "Spain"),
    ("LB", "Germany"),
    ("RB", "Brazil"),
    ("CDM", "Italy"),
    ("CM", "France"),
    ("CAM", "Japan"),
    ("LW", "Morocco"),
    ("ST", "Czechia"),
]


async def _register(
    client: AsyncClient,
    email: str = "minigames@example.com",
    username: str = "minigames_user",
) -> tuple[dict[str, str], UUID]:
    response = await client.post(
        REGISTER_URL,
        json={"email": email, "username": username, "password": PASSWORD},
    )
    assert response.status_code == 201
    data = response.json()["data"]
    headers = {"Authorization": f"Bearer {data['tokens']['access_token']}"}
    return headers, UUID(data["user"]["id"])


async def _create_content(db: AsyncSession) -> None:
    for index, (position, nationality) in enumerate(CONTENT):
        player = await create_player(
            db,
            external_id=f"mini-{index}",
            full_name=f"Mini Player {index}",
            short_name=f"M. Player {index}",
            nationality=nationality,
            primary_position=position,
            current_club=f"Mini Club {index}",
            league=f"Mini League {index % 3}",
            birth_date=date(1990 + index, 1, 1),
        )
        await create_card(
            db,
            player,
            card_name=f"Mini Card {index}",
            rarity="rare",
            overall_rating=70 + index,
            pace=50 + index * 3,
            shooting=60 + index * 2,
            passing=55 + index * 2,
            dribbling=65 + index,
            defending=40 + index,
            physical=70 + index,
        )


async def _setup_game(
    client: AsyncClient,
    db: AsyncSession,
    code: str,
    *,
    email: str = "minigames@example.com",
    username: str = "minigames_user",
) -> tuple[dict[str, str], UUID, str]:
    headers, user_id = await _register(client, email, username)
    await _create_content(db)
    await create_game_type(
        db,
        code=code,
        name=code.replace("_", " ").title(),
        description="Mini-game test",
        config=MINI_CONFIG,
    )
    await db.commit()
    return headers, user_id, code


async def _start(
    client: AsyncClient,
    headers: dict[str, str],
    code: str,
    mode: str,
    formation: str | None = None,
) -> dict:
    response = await client.post(
        f"{GAMES_URL}/{code}/start",
        headers=headers,
        json={"mode": mode, "formation": formation},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def _action(
    client: AsyncClient,
    headers: dict[str, str],
    session_id: str,
    action: str,
    payload: dict | None = None,
):
    return await client.post(
        f"{GAMES_URL}/sessions/{session_id}/action",
        headers=headers,
        json={"action": action, "payload": payload or {}},
    )


async def _server_state(
    db: AsyncSession, session_id: str
) -> dict:
    session = await db.scalar(
        select(GameSession).where(GameSession.id == UUID(session_id))
    )
    assert session is not None
    await db.refresh(session)
    return session.state


async def test_draft_game_flow(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "draft")
    data = await _start(client, headers, code, "classic", "4-1-2-1-2")

    assert data["mode"] == "classic"
    assert data["state"]["round"] == 0
    assert data["state"]["formation"] == "4-1-2-1-2"
    assert data["state"]["total_rounds"] == 11
    assert len(data["state"]["positions"]) == 11
    assert data["state"]["options"]

    session_id = data["session_id"]
    for index in range(11):
        option = data["state"]["options"][0]
        response = await _action(
            client,
            headers,
            session_id,
            "pick",
            {"card_id": option["card_id"]},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        if index < 10:
            assert data["finished"] is False
            assert data["state"]["round"] == index + 1
        else:
            assert data["finished"] is True

    assert data["result"] is not None
    assert data["result"]["score"] == data["state"]["score"]
    assert len(data["result"]["result_data"]["picks"]) == 11
    assert data["result"]["result_data"]["formation"] == "4-1-2-1-2"

    after_finish = await _action(
        client, headers, session_id, "pick", {"card_id": option["card_id"]}
    )
    assert after_finish.status_code == 409
    assert after_finish.json()["error"]["code"] == "SESSION_NOT_ACTIVE"


async def test_draft_rejects_unknown_formation(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "draft")
    response = await client.post(
        f"{GAMES_URL}/{code}/start",
        headers=headers,
        json={"mode": "classic", "formation": "9-9-9"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_FORMATION"


async def test_draft_daily_is_deterministic(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers_a, _, _ = await _setup_game(
        client, db_session, "draft", email="draft-a@example.com", username="draft_a"
    )
    headers_b, _ = await _register(
        client, "draft-b@example.com", "draft_b"
    )

    first = await _start(client, headers_a, "draft", "daily")
    second = await _start(client, headers_b, "draft", "daily")

    first_options = [
        option["card_id"] for option in first["state"]["options"]
    ]
    second_options = [
        option["card_id"] for option in second["state"]["options"]
    ]
    assert first_options == second_options


async def test_guess_player_answer_and_hints(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "guess_player")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    public = data["state"]
    assert public["hints_revealed"] == 1
    assert "player_id" not in public
    assert "answer" not in public

    state = await _server_state(db_session, session_id)
    target = state["player_name"]
    assert target not in json.dumps(public)

    reveal = await _action(
        client, headers, session_id, "reveal_hint"
    )
    assert reveal.json()["data"]["state"]["hints_revealed"] == 2

    answer = await _action(
        client, headers, session_id, "answer", {"answer": target}
    )
    body = answer.json()["data"]
    assert body["finished"] is True
    assert body["result"]["score"] == 80
    assert body["result"]["result_data"]["answer"] == target


async def test_guess_player_three_wrong_attempts(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "guess_player")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    for _ in range(2):
        response = await _action(
            client, headers, session_id, "answer", {"answer": "nobody"}
        )
        assert response.json()["data"]["finished"] is False

    final = await _action(
        client, headers, session_id, "answer", {"answer": "nobody"}
    )
    body = final.json()["data"]
    assert body["finished"] is True
    assert body["result"]["score"] == 0


async def test_penalty_five_goals_bonus(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    headers, _, code = await _setup_game(client, db_session, "penalty")
    data = await _start(client, headers, code, "easy")
    session_id = data["session_id"]

    # Never read the shot and always dive to sector 0: sector 1 is a goal.
    monkeypatch.setattr(penalty_module, "_random_unit", lambda: 1.0)
    monkeypatch.setattr(penalty_module, "_random_sector", lambda: 0)

    body = data
    for _ in range(5):
        response = await _action(
            client, headers, session_id, "shoot", {"sector": 1}
        )
        assert response.status_code == 200
        body = response.json()["data"]

    assert body["finished"] is True
    assert body["state"]["goals"] == 5
    assert body["state"]["difficulty"] == "easy"
    assert body["result"]["score"] == 1000
    assert body["result"]["result_data"]["difficulty"] == "easy"
    assert body["result"]["result_data"]["saves"] == 0
    assert len(body["state"]["log"]) == 5


async def test_penalty_legacy_mode_maps_to_medium(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "penalty")
    data = await _start(client, headers, code, "normal")

    assert data["mode"] == "medium"
    assert data["state"]["difficulty"] == "medium"


async def test_penalty_start_reuses_active_session(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "penalty")
    first = await _start(client, headers, code, "easy")
    second = await _start(client, headers, code, "expert")

    assert second["session_id"] == first["session_id"]
    assert second["mode"] == "easy"
    assert second["state"]["difficulty"] == "easy"


async def test_penalty_rejects_unknown_difficulty(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "penalty")
    response = await client.post(
        f"/api/v1/games/{code}/start",
        json={"mode": "impossible"},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_MODE"



async def test_tiki_taka_toe_full_board(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "tiki_taka_toe")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]
    cells = data["state"]["cells"]
    assert len(cells) == 9

    players = (
        (
            await db_session.execute(
                select(PlayerCatalog).where(
                    PlayerCatalog.is_active.is_(True)
                )
            )
        )
        .scalars()
        .all()
    )
    used: set[UUID] = set()
    for cell in cells:
        player = next(
            player
            for player in players
            if player.id not in used
            and (
                player.primary_position == cell["position"]
                or cell["position"] in player.secondary_positions
            )
            and player.nationality == cell["nationality"]
        )
        used.add(player.id)
        response = await _action(
            client,
            headers,
            session_id,
            "place",
            {"cell_id": cell["cell_id"], "player_id": str(player.id)},
        )
        assert response.status_code == 200
        data = response.json()["data"]

    assert data["finished"] is True
    assert data["result"]["score"] == 180
    assert len(data["state"]["filled"]) == 9


async def test_tiki_taka_toe_rejects_reused_player(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "tiki_taka_toe")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]
    first_cell = data["state"]["cells"][0]

    players = (
        (
            await db_session.execute(
                select(PlayerCatalog).where(
                    PlayerCatalog.is_active.is_(True)
                )
            )
        )
        .scalars()
        .all()
    )
    player = next(
        player
        for player in players
        if player.primary_position == first_cell["position"]
        and player.nationality == first_cell["nationality"]
    )

    placed = await _action(
        client,
        headers,
        session_id,
        "place",
        {"cell_id": first_cell["cell_id"], "player_id": str(player.id)},
    )
    assert placed.status_code == 200

    reused = await _action(
        client,
        headers,
        session_id,
        "place",
        {"cell_id": 1, "player_id": str(player.id)},
    )
    body = reused.json()["data"]
    assert body["finished"] is False
    assert body["state"]["mistakes"] == 1


async def test_higher_lower_rounds(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "higher_lower")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    state = await _server_state(db_session, session_id)
    stat = state["stat"]
    current_value = state["current"]["stats"][stat]
    next_value = state["next"]["stats"][stat]
    correct_choice = "higher" if next_value > current_value else "lower"

    correct = await _action(
        client, headers, session_id, "guess", {"choice": correct_choice}
    )
    body = correct.json()["data"]
    assert body["finished"] is False
    assert body["state"]["score"] == 10

    updated = await _server_state(db_session, session_id)
    stat = updated["stat"]
    current_value = updated["current"]["stats"][stat]
    next_value = updated["next"]["stats"][stat]
    wrong_choice = "lower" if next_value > current_value else "higher"

    wrong = await _action(
        client, headers, session_id, "guess", {"choice": wrong_choice}
    )
    final = wrong.json()["data"]
    assert final["finished"] is True
    assert final["result"]["score"] == 10


async def test_mystery_player_hint_cost(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "mystery_player")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    state = await _server_state(db_session, session_id)
    target = state["player_name"]

    reveal = await _action(
        client, headers, session_id, "reveal_hint"
    )
    assert reveal.json()["data"]["state"]["hints_revealed"] == 2

    answer = await _action(
        client, headers, session_id, "answer", {"answer": target}
    )
    body = answer.json()["data"]
    assert body["finished"] is True
    assert body["result"]["score"] == 85


async def test_minigame_cannot_be_completed_directly(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "draft")
    data = await _start(client, headers, code, "classic")

    response = await client.post(
        f"{GAMES_URL}/sessions/{data['session_id']}/complete",
        headers=headers,
        json={"score": 100},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "GAME_ACTIONS_REQUIRED"


async def test_invalid_mode(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "draft")

    response = await client.post(
        f"{GAMES_URL}/{code}/start",
        headers=headers,
        json={"mode": "impossible"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_MODE"


async def test_higher_lower_hides_next_overall_rating(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        higher_lower_module.HigherLowerGame,
        "_choose_stat",
        lambda self, mode, round_number: "overall_rating",
    )
    headers, _, code = await _setup_game(client, db_session, "higher_lower")
    data = await _start(client, headers, code, "classic")

    assert data["state"]["stat"] == "overall_rating"
    assert data["state"]["next"]["overall_rating"] == 0
    assert data["state"]["next"]["stats"]["overall_rating"] is None

    server_state = await _server_state(db_session, data["session_id"])
    assert server_state["next"]["overall_rating"] > 0


def test_cyrillic_player_answers_are_supported() -> None:
    player = SimpleNamespace(
        full_name="Lionel Messi", short_name="L. Messi"
    )

    assert normalize_text("Месси") == "messi"
    assert answers_match("Месси", player)
    assert answers_match("месси", player)
    assert answers_match("Лионель Месси", player)


async def test_higher_lower_endless_keeps_going_after_seven_rounds(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "higher_lower",
        email="endless@example.com",
        username="endless_user",
    )
    for index in range(9, 15):
        player = await create_player(
            db_session,
            external_id=f"endless-{index}",
            full_name=f"Endless Player {index}",
            short_name=f"E. Player {index}",
            nationality=CONTENT[index % len(CONTENT)][1],
            primary_position=CONTENT[index % len(CONTENT)][0],
            current_club=f"Endless Club {index}",
            league="Endless League",
            birth_date=date(1990, 1, 1),
        )
        await create_card(
            db_session,
            player,
            card_name=f"Endless Card {index}",
            rarity="rare",
            overall_rating=70 + index,
            pace=50 + index,
            shooting=60 + index,
            passing=55 + index,
            dribbling=65 + index,
            defending=40 + index,
            physical=70 + index,
        )
    await db_session.commit()

    data = await _start(client, headers, code, "endless")
    session_id = data["session_id"]

    body = data
    for _ in range(8):
        state = await _server_state(db_session, session_id)
        stat = state["stat"]
        current_value = state["current"]["stats"][stat]
        next_value = state["next"]["stats"][stat]
        choice = "higher" if next_value > current_value else "lower"
        response = await _action(
            client, headers, session_id, "guess", {"choice": choice}
        )
        assert response.status_code == 200
        body = response.json()["data"]

    assert body["finished"] is False
    assert body["state"]["round"] == 9
    assert body["state"]["mistakes"] == 0
