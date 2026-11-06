import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.games.models import GameType
from app.modules.pvp import repository as pvp_repo
from app.modules.pvp import service as pvp_service
from app.modules.ratings import repository as ratings_repo
from app.modules.ratings.models import RatingHistory
from app.services import pvp_matchmaking
from app.websocket.pvp_manager import manager
from tests.factories import create_game_type, create_player

API = settings.api_v1_prefix
REGISTER_URL = f"{API}/auth/register"
PVP_URL = f"{API}/pvp"
PASSWORD = "Password123"


@dataclass
class PvpSetup:
    headers_a: dict[str, str]
    headers_b: dict[str, str]
    user_a: UUID
    user_b: UUID
    penalty: GameType
    quiz: GameType


class FakeWebSocket:
    def __init__(self) -> None:
        self.accepted = False
        self.messages: list[dict] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_json(self, payload: dict) -> None:
        self.messages.append(payload)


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


async def _setup(
    client: AsyncClient, db: AsyncSession
) -> PvpSetup:
    headers_a, user_a = await _register(
        client, "pvp-a@example.com", "pvp_user_a"
    )
    headers_b, user_b = await _register(
        client, "pvp-b@example.com", "pvp_user_b"
    )

    penalty = await create_game_type(
        db,
        code="pvp_penalty",
        name="PvP Penalty",
        config={"pvp": True, "time_limit_seconds": 600, "max_score": 5},
    )
    quiz = await create_game_type(
        db,
        code="pvp_quiz",
        name="PvP Quiz",
        config={"pvp": True, "time_limit_seconds": 600, "max_score": 5},
    )

    for index in range(6):
        await create_player(
            db,
            external_id=f"pvp-content-{index}",
            full_name=f"PvP Content {index}",
            short_name=f"PVP {index}",
            nationality="Testland",
            primary_position="CM",
            current_club=f"PvP Club {index}",
            league="PvP League",
            birth_date=date(1990 + index, 1, 1),
        )
    await db.commit()

    return PvpSetup(
        headers_a=headers_a,
        headers_b=headers_b,
        user_a=user_a,
        user_b=user_b,
        penalty=penalty,
        quiz=quiz,
    )


async def _start_room_match(
    client: AsyncClient,
    setup: PvpSetup,
    game_code: str,
) -> dict:
    created = await client.post(
        f"{PVP_URL}/rooms",
        headers=setup.headers_a,
        json={"game_code": game_code},
    )
    assert created.status_code == 200
    room = created.json()["data"]

    joined = await client.post(
        f"{PVP_URL}/rooms/join",
        headers=setup.headers_b,
        json={"code": room["code"]},
    )
    assert joined.status_code == 200

    await client.post(
        f"{PVP_URL}/rooms/{room['id']}/ready",
        headers=setup.headers_b,
    )
    ready = await client.post(
        f"{PVP_URL}/rooms/{room['id']}/ready",
        headers=setup.headers_a,
    )
    assert ready.status_code == 200
    assert ready.json()["data"]["status"] == "IN_PROGRESS"
    return ready.json()["data"]


async def test_room_flow_and_pvp_games_hidden(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    games = await client.get(f"{API}/games")
    codes = {game["code"] for game in games.json()["data"]}
    assert "pvp_penalty" not in codes
    assert "pvp_quiz" not in codes

    room = await _start_room_match(client, setup, "pvp_penalty")

    assert room["match_id"] is not None
    assert len(room["members"]) == 2
    assert room["match_state"]["game_code"] == "pvp_penalty"
    assert room["match_state"]["round"] == 1
    assert room["match_state"]["finished"] is False

    full_headers, _ = await _register(
        client, "pvp-c@example.com", "pvp_user_c"
    )
    full = await client.post(
        f"{PVP_URL}/rooms/join",
        headers=full_headers,
        json={"code": room["code"]},
    )
    assert full.status_code == 409
    assert full.json()["error"]["code"] == "ROOM_NOT_AVAILABLE"

    leave = await client.post(
        f"{PVP_URL}/rooms/{room['id']}/leave",
        headers=setup.headers_a,
    )
    assert leave.status_code == 409

    invalid = await client.post(
        f"{PVP_URL}/rooms",
        headers=setup.headers_a,
        json={"game_code": "draft"},
    )
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "INVALID_PVP_GAME"


async def test_quick_match_and_cancel(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    first = await client.post(
        f"{PVP_URL}/quick-match",
        headers=setup.headers_a,
        json={"game_code": "pvp_penalty"},
    )
    assert first.status_code == 200
    assert first.json()["data"]["matched"] is False
    assert first.json()["data"]["queue_position"] == 1

    second = await client.post(
        f"{PVP_URL}/quick-match",
        headers=setup.headers_b,
        json={"game_code": "pvp_penalty"},
    )
    second_data = second.json()["data"]
    assert second_data["matched"] is True
    assert second_data["room_id"]
    assert second_data["match_id"]
    assert second_data["opponent_username"] == "pvp_user_a"
    assert second_data["opponent_user_id"] == str(setup.user_a)
    assert second_data["opponent_rating"] == settings.default_rating
    assert "opponent_avatar_url" in second_data

    status = await client.get(
        f"{PVP_URL}/quick-match/status",
        headers=setup.headers_a,
        params={"game_code": "pvp_penalty"},
    )
    assert status.json()["data"]["matched"] is True
    assert status.json()["data"]["room_id"] == second_data["room_id"]

    cancel_matched = await client.delete(
        f"{PVP_URL}/quick-match",
        headers=setup.headers_a,
        params={"game_code": "pvp_penalty"},
    )
    assert cancel_matched.json()["data"]["matched"] is True

    headers_c, _ = await _register(
        client, "pvp-cancel@example.com", "pvp_cancel"
    )
    queued = await client.post(
        f"{PVP_URL}/quick-match",
        headers=headers_c,
        json={"game_code": "pvp_penalty"},
    )
    assert queued.json()["data"]["matched"] is False

    cancelled = await client.delete(
        f"{PVP_URL}/quick-match",
        headers=headers_c,
        params={"game_code": "pvp_penalty"},
    )
    assert cancelled.json()["data"]["matched"] is False
    assert "Removed" in cancelled.json()["data"]["message"]

    after = await client.get(
        f"{PVP_URL}/quick-match/status",
        headers=headers_c,
        params={"game_code": "pvp_penalty"},
    )
    assert after.json()["data"]["matched"] is False
    assert after.json()["data"]["message"] == "Not in queue"


async def test_penalty_match_completion_and_elo(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    setup = await _setup(client, db_session)
    room = await _start_room_match(client, setup, "pvp_penalty")
    room_id = UUID(room["id"])
    match_id = UUID(room["match_id"])

    monkeypatch.setattr(pvp_service.secrets, "randbelow", lambda _: 0)

    final = None
    for _ in range(5):
        first = await pvp_service.submit_action(
            db_session, setup.user_a, room_id, {"sector": 1}
        )
        assert first.state is not None
        second = await pvp_service.submit_action(
            db_session, setup.user_b, room_id, {"sector": 0}
        )
        assert second.state is not None
        final = second

    assert final is not None
    assert final.events[-1]["type"] == "match_finished"
    assert final.state["finished"] is True
    assert final.state["scores"] == {
        "pvp_user_a": 5,
        "pvp_user_b": 0,
    }
    assert final.state["winner"] == "pvp_user_a"

    match = await pvp_repo.get_match(db_session, match_id)
    assert match is not None
    assert match.status == "FINISHED"
    assert match.winner_user_id == setup.user_a

    players = await pvp_repo.list_match_players(db_session, match_id)
    results = {user.username: (player, user) for player, user in players}
    assert results["pvp_user_a"][0].result == "WIN"
    assert results["pvp_user_b"][0].result == "LOSS"
    assert results["pvp_user_a"][0].rating_delta == 16
    assert results["pvp_user_b"][0].rating_delta == -16

    rating_a = await ratings_repo.get_user_rating(
        db_session, setup.user_a, setup.penalty.id
    )
    rating_b = await ratings_repo.get_user_rating(
        db_session, setup.user_b, setup.penalty.id
    )
    assert rating_a is not None and rating_a.rating == 1016
    assert rating_b is not None and rating_b.rating == 984

    history_count = await db_session.scalar(
        select(func.count())
        .select_from(RatingHistory)
        .where(RatingHistory.idempotency_key == f"pvp:{match_id}")
    )
    assert history_count == 2

    room_row = await pvp_repo.get_room(db_session, room_id)
    assert room_row is not None and room_row.status == "FINISHED"

    again = await pvp_service.submit_action(
        db_session, setup.user_a, room_id, {"sector": 1}
    )
    assert again.events == []
    assert again.state is not None and again.state["finished"] is True

    rating_a = await ratings_repo.get_user_rating(
        db_session, setup.user_a, setup.penalty.id
    )
    assert rating_a is not None and rating_a.rating == 1016


async def test_quiz_match_hides_answers_until_round_end(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)
    room = await _start_room_match(client, setup, "pvp_quiz")
    room_id = UUID(room["id"])
    match_id = UUID(room["match_id"])

    public = json.dumps(room["match_state"])
    assert "correct_index" not in public
    assert "questions" not in public

    final = None
    for _ in range(5):
        match = await pvp_repo.get_match(db_session, match_id)
        assert match is not None
        state = match.state
        round_index = int(state["round"])
        question = state["questions"][round_index]
        correct = int(question["correct_index"])
        wrong = (correct + 1) % len(question["options"])

        first = await pvp_service.submit_action(
            db_session, setup.user_a, room_id, {"option": correct}
        )
        assert first.state is not None
        assert "correct_index" not in json.dumps(first.state)
        second = await pvp_service.submit_action(
            db_session, setup.user_b, room_id, {"option": wrong}
        )
        assert second.state is not None
        final = second

    assert final is not None
    assert final.events[-1]["type"] == "match_finished"
    assert final.state["scores"] == {
        "pvp_user_a": 5,
        "pvp_user_b": 0,
    }
    assert final.state["winner"] == "pvp_user_a"

    rating_a = await ratings_repo.get_user_rating(
        db_session, setup.user_a, setup.quiz.id
    )
    rating_b = await ratings_repo.get_user_rating(
        db_session, setup.user_b, setup.quiz.id
    )
    assert rating_a is not None and rating_a.rating == 1016
    assert rating_b is not None and rating_b.rating == 984


async def test_ws_manager_broadcast_and_reconnect() -> None:
    manager.rooms.clear()
    room_id = str(uuid4())
    user_a = uuid4()
    user_b = uuid4()
    socket_a = FakeWebSocket()
    socket_b = FakeWebSocket()

    try:
        await manager.connect(room_id, user_a, socket_a)
        await manager.connect(room_id, user_b, socket_b)
        assert socket_a.accepted and socket_b.accepted
        assert manager.is_connected(room_id, user_a)

        await manager.broadcast(room_id, {"type": "round_result"})
        assert socket_a.messages[-1] == {"type": "round_result"}
        assert socket_b.messages[-1] == {"type": "round_result"}

        await manager.send_to_user(
            room_id, user_a, {"type": "state"}
        )
        assert socket_a.messages[-1] == {"type": "state"}

        manager.disconnect(room_id, user_b)
        await manager.broadcast(room_id, {"type": "match_finished"})
        assert socket_a.messages[-1] == {"type": "match_finished"}
        assert not manager.is_connected(room_id, user_b)
    finally:
        manager.rooms.clear()


async def test_quick_match_lock_and_queue_cleanup(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)

    await pvp_matchmaking.quick_match(
        db_session, setup.user_a, "pvp_penalty"
    )
    status = await pvp_matchmaking.quick_match_status(
        setup.user_a, "pvp_penalty"
    )
    assert status.matched is False
    assert status.queue_position == 1

    await pvp_matchmaking.cancel_quick_match(
        setup.user_a, "pvp_penalty"
    )
    status = await pvp_matchmaking.quick_match_status(
        setup.user_a, "pvp_penalty"
    )
    assert status.matched is False
    assert status.message == "Not in queue"


async def test_pvp_round_timeout_resolves_round(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    setup = await _setup(client, db_session)
    room = await _start_room_match(client, setup, "pvp_penalty")
    room_id = UUID(room["id"])
    match_id = UUID(room["match_id"])

    match = await pvp_repo.get_match(db_session, match_id)
    assert match is not None
    state = dict(match.state)
    state["round_deadline"] = (
        datetime.now(UTC) - timedelta(seconds=1)
    ).isoformat()
    match.state = state
    await db_session.commit()

    result = await pvp_service.resolve_timeout(
        db_session, setup.user_a, room_id
    )
    assert result.events[-1]["type"] == "round_result"
    assert result.state is not None
    assert result.state["round"] == 2
    assert result.state["round_deadline"] is not None
    payload = result.events[-1]["data"]["log"]
    assert all(item["timed_out"] for item in payload["results"])

    no_op = await pvp_service.resolve_timeout(
        db_session, setup.user_a, room_id
    )
    assert no_op.events == []
