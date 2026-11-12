import json
from datetime import date
from types import SimpleNamespace
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.cards.models import PlayerCard
from app.modules.games.minigames import higher_lower as higher_lower_module
from app.modules.games.minigames import penalty as penalty_module
from app.modules.games.minigames.common import (
    ambiguity_index,
    answers_match,
    normalize_text,
)
from app.modules.games.minigames.pool import load_pool
from app.modules.games.models import GameSession
from app.modules.players.models import PlayerCatalog
from app.modules.squads.formations import FORMATIONS
from tests.factories import (
    create_card,
    create_career_entry,
    create_game_type,
    create_player,
    create_user_card,
)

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


async def _create_hint_content(db: AsyncSession) -> None:
    """OVR >= 80 players with two-club careers for the knowledge games."""

    for index in range(6):
        position, nationality = CONTENT[index % len(CONTENT)]
        player = await create_player(
            db,
            external_id=f"hint-{index}",
            full_name=f"Hint Player {index}",
            short_name=f"H. Player {index}",
            nationality=nationality,
            primary_position=position,
            current_club=f"Hint Club {index}",
            league=f"Hint League {index % 2}",
            birth_date=date(1990 + index, 1, 1),
            popularity_level=4,
            quiz_enabled=True,
        )
        await create_card(
            db,
            player,
            card_name=f"Hint Card {index}",
            rarity="rare",
            overall_rating=84 + index,
            pace=80 + index,
            shooting=78 + index,
            passing=75 + index,
            dribbling=80 + index,
            defending=60 + index,
            physical=70 + index,
        )
        await create_career_entry(
            db,
            player,
            team_name=f"Hint Academy {index}",
            start_date=date(2019, 7, 1),
            end_date=date(2022, 6, 30),
        )
        await create_career_entry(
            db,
            player,
            team_name=f"Hint Club {index}",
            start_date=date(2023, 7, 1),
            end_date=None,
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
    if code in {"guess_player", "mystery_player"}:
        await _create_hint_content(db)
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
    difficulty: str | None = None,
    challenge: str | None = None,
) -> dict:
    response = await client.post(
        f"{GAMES_URL}/{code}/start",
        headers=headers,
        json={
            "mode": mode,
            "formation": formation,
            "difficulty": difficulty,
            "challenge": challenge,
        },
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


async def _server_state(db: AsyncSession, session_id: str) -> dict:
    session = await db.scalar(select(GameSession).where(GameSession.id == UUID(session_id)))
    assert session is not None
    await db.refresh(session)
    return session.state


async def _complete_draft(
    client: AsyncClient,
    headers: dict[str, str],
    data: dict,
) -> dict:
    while not data["state"].get("finished"):
        state = data["state"]
        assert state["options"], "Draft has no options before completion"
        option = state["options"][0]
        response = await _action(
            client,
            headers,
            data["session_id"],
            "pick",
            {"card_id": option["card_id"]},
        )
        assert response.status_code == 200, response.text
        data = response.json()["data"]
    return data


async def test_draft_game_flow(client: AsyncClient, db_session: AsyncSession) -> None:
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


async def test_draft_daily_is_deterministic(client: AsyncClient, db_session: AsyncSession) -> None:
    headers_a, _, _ = await _setup_game(
        client, db_session, "draft", email="draft-a@example.com", username="draft_a"
    )
    headers_b, _ = await _register(client, "draft-b@example.com", "draft_b")

    first = await _start(client, headers_a, "draft", "daily")
    second = await _start(client, headers_b, "draft", "daily")

    first_options = [option["card_id"] for option in first["state"]["options"]]
    second_options = [option["card_id"] for option in second["state"]["options"]]
    assert first_options == second_options


async def test_guess_player_shows_career_and_scores(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "guess_player")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    public = data["state"]
    assert len(public["career"]) >= 2
    assert public["nationality"]
    assert public["position"]
    assert "hints" not in public
    assert "player_id" not in public
    assert "answer" not in public
    assert "photo_url" in public

    state = await _server_state(db_session, session_id)
    target = state["player_name"]
    assert target not in json.dumps(public)

    reveal = await _action(client, headers, session_id, "reveal_hint")
    assert reveal.status_code == 400
    assert reveal.json()["error"]["code"] == "UNKNOWN_ACTION"

    answer = await _action(client, headers, session_id, "answer", {"answer": target})
    body = answer.json()["data"]
    assert body["finished"] is True
    assert body["result"]["score"] >= public["base_score"]
    assert body["result"]["result_data"]["answer"] == target
    assert "overall_rating" not in body["result"]["result_data"]["player"]
    assert "photo_url" in body["result"]["result_data"]["player"]

    finished_public = body["state"]
    assert finished_public["answer"] == target
    assert finished_public["player"]["name"] == target


async def test_guess_player_three_wrong_attempts(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "guess_player")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    for _ in range(2):
        response = await _action(client, headers, session_id, "answer", {"answer": "nobody"})
        assert response.json()["data"]["finished"] is False

    final = await _action(client, headers, session_id, "answer", {"answer": "nobody"})
    body = final.json()["data"]
    assert body["finished"] is True
    assert body["result"]["score"] == 0


async def test_quiz_pool_accepts_players_without_cards(
    db_session: AsyncSession,
) -> None:
    no_card = await create_player(
        db_session,
        external_id="quiz-legend",
        full_name="Legend Player",
        short_name="L. Player",
        nationality="Brazil",
        primary_position="ST",
        current_club="Legend Club",
        league="Legend League",
        quiz_enabled=True,
        popularity_level=5,
    )
    await create_career_entry(
        db_session,
        no_card,
        team_name="Legend Academy",
        start_date=date(1990, 1, 1),
        end_date=date(1995, 12, 31),
    )
    await create_career_entry(
        db_session,
        no_card,
        team_name="Legend Club",
        start_date=date(1996, 1, 1),
        end_date=date(2000, 12, 31),
    )
    disabled = await create_player(
        db_session,
        external_id="quiz-disabled",
        full_name="Disabled Player",
        short_name="D. Player",
        nationality="Spain",
        primary_position="CM",
        current_club="Disabled Club",
        league="Disabled League",
        quiz_enabled=False,
    )
    await create_career_entry(
        db_session,
        disabled,
        team_name="Disabled Academy",
        start_date=date(1990, 1, 1),
        end_date=date(1995, 12, 31),
    )
    await create_career_entry(
        db_session,
        disabled,
        team_name="Disabled Club",
        start_date=date(1996, 1, 1),
        end_date=date(2000, 12, 31),
    )
    await db_session.flush()

    pool = await load_pool(db_session, require_career=True)
    ids = {entry.player_id for entry in pool}

    assert str(no_card.id) in ids
    assert str(disabled.id) not in ids


async def test_ambiguous_surname_is_not_accepted(db_session: AsyncSession) -> None:
    cristiano = await create_player(
        db_session,
        external_id="quiz-cristiano",
        full_name="Cristiano Ronaldo",
        short_name="C. Ronaldo",
        nationality="Portugal",
        primary_position="ST",
    )
    ronaldo = await create_player(
        db_session,
        external_id="quiz-ronaldo",
        full_name="Ronaldo Nazario",
        short_name="R. Nazario",
        nationality="Brazil",
        primary_position="ST",
    )
    cristiano.alternative_names = ["Ronaldo"]
    ronaldo.alternative_names = ["Ronaldo"]
    await db_session.flush()

    players = [cristiano, ronaldo]
    ambiguous = ambiguity_index(players)

    assert "ronaldo" in ambiguous
    assert not answers_match("Ronaldo", cristiano, ambiguous=ambiguous)
    assert not answers_match("Ronaldo", ronaldo, ambiguous=ambiguous)
    assert answers_match("Cristiano Ronaldo", cristiano, ambiguous=ambiguous)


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
        response = await _action(client, headers, session_id, "shoot", {"sector": 1})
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


async def test_tiki_taka_toe_full_board(client: AsyncClient, db_session: AsyncSession) -> None:
    headers, _, code = await _setup_game(client, db_session, "tiki_taka_toe")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]
    cells = data["state"]["cells"]
    assert len(cells) == 9

    players = (
        (await db_session.execute(select(PlayerCatalog).where(PlayerCatalog.is_active.is_(True))))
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
        (await db_session.execute(select(PlayerCatalog).where(PlayerCatalog.is_active.is_(True))))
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


async def test_higher_lower_rounds(client: AsyncClient, db_session: AsyncSession) -> None:
    headers, _, code = await _setup_game(client, db_session, "higher_lower")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    state = await _server_state(db_session, session_id)
    stat = state["stat"]
    current_value = state["current"]["stats"][stat]
    next_value = state["next"]["stats"][stat]
    correct_choice = "higher" if next_value > current_value else "lower"

    correct = await _action(client, headers, session_id, "guess", {"choice": correct_choice})
    body = correct.json()["data"]
    assert body["finished"] is False
    assert body["state"]["score"] == 10

    updated = await _server_state(db_session, session_id)
    stat = updated["stat"]
    current_value = updated["current"]["stats"][stat]
    next_value = updated["next"]["stats"][stat]
    wrong_choice = "lower" if next_value > current_value else "higher"

    wrong = await _action(client, headers, session_id, "guess", {"choice": wrong_choice})
    final = wrong.json()["data"]
    assert final["finished"] is True
    assert final["result"]["score"] == 10


async def test_mystery_player_hints_and_scores(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(client, db_session, "mystery_player")
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    public = data["state"]
    assert public["hints_total"] == 4
    assert public["hints_revealed"] == 1
    assert public["hints"][0]["key"] == "nationality"
    assert public["hints"][0]["revealed"] is True
    assert public["hints"][1]["revealed"] is False
    assert "value" not in public["hints"][1]
    assert "photo_url" in public
    assert "silhouette" not in json.dumps(public)

    state = await _server_state(db_session, session_id)
    target = state["player_name"]

    reveal = await _action(client, headers, session_id, "reveal_hint")
    revealed_public = reveal.json()["data"]["state"]
    assert revealed_public["hints_revealed"] == 2
    assert revealed_public["hints"][1]["key"] == "league"
    assert revealed_public["hints"][1]["revealed"] is True
    assert revealed_public["hints"][2]["revealed"] is False

    answer = await _action(client, headers, session_id, "answer", {"answer": target})
    body = answer.json()["data"]
    assert body["finished"] is True
    assert body["result"]["score"] == 300
    assert body["result"]["result_data"]["hints_revealed"] == 2
    assert body["result"]["result_data"]["player"]["name"] == target
    assert "photo_url" in body["result"]["result_data"]["player"]


async def test_mystery_player_wrong_answer_requires_next_hint(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "mystery_player",
        email="mystery-wrong@example.com",
        username="mystery_wrong",
    )
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    wrong = await _action(client, headers, session_id, "answer", {"answer": "nobody"})
    assert wrong.status_code == 200
    assert wrong.json()["data"]["finished"] is False
    assert wrong.json()["data"]["state"]["can_answer"] is False

    blocked = await _action(client, headers, session_id, "answer", {"answer": "nobody"})
    assert blocked.status_code == 400
    assert blocked.json()["error"]["code"] == "NEXT_HINT_REQUIRED"

    for _ in range(3):
        reveal = await _action(client, headers, session_id, "reveal_hint")
        assert reveal.status_code == 200
    state = await _server_state(db_session, session_id)
    target = state["player_name"]

    wrong_last = await _action(client, headers, session_id, "answer", {"answer": "nobody"})
    body = wrong_last.json()["data"]
    assert body["finished"] is True
    assert body["result"]["score"] == 0
    assert body["result"]["result_data"]["answer"] == target


async def test_guess_player_endless_advances_rounds(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id, code = await _setup_game(
        client,
        db_session,
        "guess_player",
        email="guess-endless@example.com",
        username="guess_endless",
    )
    data = await _start(client, headers, code, "endless")
    session_id = data["session_id"]
    first_state = await _server_state(db_session, session_id)
    first_player_id = first_state["player_id"]

    answer = await _action(
        client,
        headers,
        session_id,
        "answer",
        {"answer": first_state["player_name"]},
    )
    body = answer.json()["data"]
    assert body["finished"] is False
    assert body["state"]["awaiting_next"] is True
    assert body["state"]["answer"] == first_state["player_name"]
    first_points = body["state"]["round_result"]["points"]

    next_round = await _action(client, headers, session_id, "next_round")
    next_body = next_round.json()["data"]
    assert next_body["finished"] is False
    assert next_body["state"]["round"] == 2
    assert next_body["state"]["attempts"] == 0
    assert next_body["state"]["awaiting_next"] is False
    assert "answer" not in next_body["state"]
    second_state = await _server_state(db_session, session_id)
    assert second_state["player_id"] != first_player_id

    wrong = await _action(client, headers, session_id, "answer", {"answer": "nobody"})
    final = wrong.json()["data"]
    assert final["finished"] is True
    assert final["result"]["score"] == first_points
    assert final["result"]["result_data"]["rounds"] == 2
    assert final["result"]["result_data"]["correct_count"] == 1
    assert final["result"]["result_data"]["wrong_count"] == 1
    assert user_id


async def test_guess_player_avoids_recent_players(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "guess_player",
        email="guess-repeat@example.com",
        username="guess_repeat",
    )
    first = await _start(client, headers, code, "classic")
    first_state = await _server_state(db_session, first["session_id"])
    answer = await _action(
        client,
        headers,
        first["session_id"],
        "answer",
        {"answer": first_state["player_name"]},
    )
    assert answer.json()["data"]["finished"] is True

    second = await _start(client, headers, code, "classic")
    second_state = await _server_state(db_session, second["session_id"])
    assert second_state["player_id"] != first_state["player_id"]


async def test_daily_guess_player_is_deterministic_and_once_per_day(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers_a, _, code = await _setup_game(
        client,
        db_session,
        "guess_player",
        email="guess-daily-a@example.com",
        username="guess_daily_a",
    )
    headers_b, _ = await _register(client, "guess-daily-b@example.com", "guess_daily_b")
    first = await _start(
        client, headers_a, code, "daily", difficulty="hard"
    )
    second = await _start(client, headers_b, code, "daily")
    assert first["state"]["difficulty"] == "medium"
    assert second["state"]["difficulty"] == "medium"
    first_state = await _server_state(db_session, first["session_id"])
    second_state = await _server_state(db_session, second["session_id"])
    assert first_state["player_id"] == second_state["player_id"]

    answer = await _action(
        client,
        headers_a,
        first["session_id"],
        "answer",
        {"answer": first_state["player_name"]},
    )
    assert answer.json()["data"]["finished"] is True

    retry = await client.post(
        f"{GAMES_URL}/{code}/start",
        headers=headers_a,
        json={"mode": "daily"},
    )
    assert retry.status_code == 429


async def test_daily_leaderboard_lists_completed_run(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "guess_player",
        email="guess-lb@example.com",
        username="guess_lb",
    )
    data = await _start(client, headers, code, "daily")
    state = await _server_state(db_session, data["session_id"])
    answer = await _action(
        client,
        headers,
        data["session_id"],
        "answer",
        {"answer": state["player_name"]},
    )
    result = answer.json()["data"]["result"]

    response = await client.get(
        f"{API}/leaderboard/game/{code}/daily"
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["scope"] == "daily"
    assert payload["meta"]["game_code"] == code
    assert payload["data"][0]["score"] == result["score"]
    assert payload["data"][0]["username"] == "guess_lb"


async def test_mystery_player_all_hint_rewards(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "mystery_player",
        email="mystery-rewards@example.com",
        username="mystery_rewards",
    )
    for revealed, expected in ((1, 400), (2, 300), (3, 200), (4, 100)):
        data = await _start(client, headers, code, "classic")
        session_id = data["session_id"]
        for _ in range(revealed - 1):
            response = await _action(client, headers, session_id, "reveal_hint")
            assert response.status_code == 200
        state = await _server_state(db_session, session_id)
        answer = await _action(
            client,
            headers,
            session_id,
            "answer",
            {"answer": state["player_name"]},
        )
        body = answer.json()["data"]
        assert body["finished"] is True
        assert body["result"]["score"] == expected
        assert body["result"]["result_data"]["hints_revealed"] == revealed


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


async def test_invalid_mode(client: AsyncClient, db_session: AsyncSession) -> None:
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
    player = SimpleNamespace(full_name="Lionel Messi", short_name="L. Messi")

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
        response = await _action(client, headers, session_id, "guess", {"choice": choice})
        assert response.status_code == 200
        body = response.json()["data"]

    assert body["finished"] is False
    assert body["state"]["round"] == 9
    assert body["state"]["mistakes"] == 0


def test_draft_has_seven_formations() -> None:
    assert len(FORMATIONS) == 7
    assert {"3-4-3", "5-3-2"} <= set(FORMATIONS)
    for formation in FORMATIONS.values():
        assert len(formation.slots) == 11


async def test_draft_captain_chemistry_and_final_rating(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "draft",
        email="draft-captain@example.com",
        username="draft_captain",
    )
    data = await _start(client, headers, code, "classic", "4-3-3", "hard")
    state = data["state"]

    assert state["difficulty"] == "hard"
    assert len(state["captain_options"]) == 3
    assert state["captain"] is not None
    assert state["captain_confirmed"] is False

    chosen = next(
        option
        for option in state["captain_options"]
        if option["card_id"] != state["captain"]["card_id"]
    )
    response = await _action(
        client,
        headers,
        data["session_id"],
        "choose_captain",
        {"card_id": chosen["card_id"]},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["state"]["captain"]["card_id"] == chosen["card_id"]
    assert data["state"]["captain_confirmed"] is True

    data = await _complete_draft(client, headers, data)
    result = data["result"]["result_data"]

    assert result["captain"]["card_id"] == chosen["card_id"]
    assert result["chemistry"] > 0
    assert result["chemistry_links"]
    assert set(result["line_ratings"]) == {
        "attack",
        "midfield",
        "defense",
        "goalkeeper",
    }
    assert result["average_ovr"] > 0
    assert result["overall_rating"] > 0
    assert result["score"] == data["result"]["score"]


async def test_draft_challenge_conditions_are_server_checked(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "draft",
        email="draft-challenge@example.com",
        username="draft_challenge",
    )
    data = await _start(
        client,
        headers,
        code,
        "challenge",
        "4-3-3",
        "hard",
        "under_85",
    )
    assert data["state"]["challenge"] == "under_85"

    data = await _complete_draft(client, headers, data)
    result = data["result"]["result_data"]

    assert result["conditions_passed"] is True
    assert result["conditions"][0]["code"] == "under_85"
    assert result["conditions"][0]["passed"] is True
    assert result["reward_multiplier"]["coins"] > 1.0


async def test_draft_failed_challenge_reduces_reward(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "draft",
        email="draft-fail@example.com",
        username="draft_fail",
    )
    data = await _start(client, headers, code, "challenge", "4-3-3", "medium", "five_leagues")
    data = await _complete_draft(client, headers, data)
    result = data["result"]["result_data"]

    assert result["conditions_passed"] is False
    assert result["conditions"][0]["passed"] is False
    assert result["reward_multiplier"]["coins"] < 1.0


async def test_draft_daily_mode_is_once_per_day(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "draft",
        email="draft-daily-limit@example.com",
        username="draft_daily_limit",
    )
    data = await _start(client, headers, code, "daily")
    await _complete_draft(client, headers, data)

    second = await client.post(
        f"{GAMES_URL}/{code}/start",
        headers=headers,
        json={"mode": "daily"},
    )

    assert second.status_code == 429
    assert second.json()["error"]["code"] == "GAME_LIMIT_REACHED"
    assert second.json()["error"]["details"]["mode"] == "daily"


async def test_draft_history_contains_squad_and_captain(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "draft",
        email="draft-history@example.com",
        username="draft_history",
    )
    data = await _start(client, headers, code, "classic")
    await _complete_draft(client, headers, data)

    response = await client.get(f"{GAMES_URL}/draft/history", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total"] == 1
    item = body["data"][0]
    assert item["mode"] == "classic"
    assert len(item["result_data"]["picks"]) == 11
    assert item["result_data"]["captain"] is not None
    assert item["result_data"]["chemistry"] >= 0


async def test_club_draft_uses_only_owned_cards(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, user_id, code = await _setup_game(
        client,
        db_session,
        "draft",
        email="draft-club@example.com",
        username="draft_club",
    )

    empty = await client.post(
        f"{GAMES_URL}/{code}/start",
        headers=headers,
        json={"mode": "club"},
    )
    assert empty.status_code == 409
    assert empty.json()["error"]["code"] == "GAME_UNAVAILABLE"

    cards = list(
        (await db_session.execute(select(PlayerCard).where(PlayerCard.is_active.is_(True))))
        .scalars()
        .all()
    )
    for card in cards:
        await create_user_card(db_session, user_id, card)
    await db_session.commit()

    data = await _start(client, headers, code, "club")
    owned_ids = {str(card.id) for card in cards}
    option_ids = {option["card_id"] for option in data["state"]["options"]}
    assert option_ids
    assert option_ids <= owned_ids


async def test_penalty_keeper_guess_bonus_and_streak(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "penalty",
        email="penalty-keeper@example.com",
        username="penalty_keeper",
    )
    data = await _start(client, headers, code, "easy")
    session_id = data["session_id"]

    monkeypatch.setattr(penalty_module, "_random_unit", lambda: 1.0)
    monkeypatch.setattr(penalty_module, "_random_sector", lambda: 0)

    first = await _action(
        client,
        headers,
        session_id,
        "shoot",
        {"sector": 1, "keeper_guess": 0},
    )
    body = first.json()["data"]
    assert body["state"]["goals"] == 1
    assert body["state"]["streak"] == 1
    assert body["state"]["keeper_guesses_correct"] == 1
    assert body["state"]["score"] == 140

    second = await _action(
        client,
        headers,
        session_id,
        "shoot",
        {"sector": 1, "keeper_guess": 0},
    )
    body = second.json()["data"]
    assert body["state"]["streak"] == 2
    assert body["state"]["best_streak"] == 2
    assert body["state"]["score"] == 305


async def test_penalty_rejects_invalid_keeper_guess(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "penalty",
        email="penalty-guess@example.com",
        username="penalty_guess",
    )
    data = await _start(client, headers, code, "easy")

    response = await _action(
        client,
        headers,
        data["session_id"],
        "shoot",
        {"sector": 1, "keeper_guess": 5},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_KEEPER_GUESS"


async def test_guess_player_difficulty_changes_scoring(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "guess_player",
        email="guess-hard@example.com",
        username="guess_hard",
    )
    data = await _start(client, headers, code, "classic", difficulty="hard")
    assert data["state"]["difficulty"] == "hard"
    assert data["state"]["difficulty_label"] == "Сложная"
    assert data["state"]["max_attempts"] == 2

    server_state = await _server_state(db_session, data["session_id"])
    answer = await _action(
        client,
        headers,
        data["session_id"],
        "answer",
        {"answer": server_state["player_name"]},
    )
    body = answer.json()["data"]
    assert body["finished"] is True
    assert body["result"]["score"] >= data["state"]["base_score"]
    assert body["result"]["score"] <= data["state"]["base_score"] + 60


async def test_higher_lower_streak_multiplier(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "higher_lower",
        email="higher-streak@example.com",
        username="higher_streak",
    )
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    for expected in (10, 30):
        state = await _server_state(db_session, session_id)
        stat = state["stat"]
        current_value = state["current"]["stats"][stat]
        next_value = state["next"]["stats"][stat]
        choice = "higher" if next_value > current_value else "lower"
        response = await _action(client, headers, session_id, "guess", {"choice": choice})
        body = response.json()["data"]
        assert body["state"]["score"] == expected

    assert body["state"]["streak"] == 2
    assert body["state"]["best_streak"] == 2
    assert body["state"]["multiplier"] == 2


async def test_tiki_taka_reports_completed_lines(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    headers, _, code = await _setup_game(
        client,
        db_session,
        "tiki_taka_toe",
        email="tiki-lines@example.com",
        username="tiki_lines",
    )
    data = await _start(client, headers, code, "classic")
    session_id = data["session_id"]

    while not data["state"].get("finished"):
        state = await _server_state(db_session, session_id)
        empty = next(cell for cell in state["cells"] if str(cell["cell_id"]) not in state["filled"])
        players = list(
            (
                await db_session.execute(
                    select(PlayerCatalog).where(PlayerCatalog.is_active.is_(True))
                )
            )
            .scalars()
            .all()
        )
        player = next(
            item
            for item in players
            if (
                item.primary_position == empty["position"]
                or empty["position"] in item.secondary_positions
            )
            and item.nationality == empty["nationality"]
            and str(item.id) not in state["used_player_ids"]
        )
        response = await _action(
            client,
            headers,
            session_id,
            "place",
            {"cell_id": empty["cell_id"], "player_id": str(player.id)},
        )
        data = response.json()["data"]

    assert data["result"]["score"] == 180
    assert data["result"]["result_data"]["completed_lines"] == 8
    assert len(data["result"]["result_data"]["lines"]) == 8
