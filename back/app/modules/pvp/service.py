import copy
import secrets
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import QuestEventType
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.logging import get_logger
from app.modules.achievements import service as achievement_service
from app.modules.games.models import GameType
from app.modules.players.models import PlayerCatalog
from app.modules.profiles.models import Profile
from app.modules.pvp import repository as repo
from app.modules.pvp.models import (
    PvpMatch,
    PvpMatchPlayer,
    PvpRoom,
    PvpRoomMember,
)
from app.modules.pvp.schemas import (
    PvpActionResult,
    PvpMemberRead,
    PvpRoomRead,
)
from app.modules.quests import service as quest_service
from app.modules.ratings.models import UserRating
from app.modules.users.models import User
from app.services import rating_service
from app.utils.random import generate_room_code
from app.utils.time import utcnow

logger = get_logger(__name__)

PVP_GAMES = {"pvp_penalty", "pvp_quiz"}
TOTAL_ROUNDS = 5
ROOM_TTL_MINUTES = 10
ROUND_SECONDS = settings.pvp_round_seconds


def _round_deadline() -> str:
    return (utcnow() + timedelta(seconds=ROUND_SECONDS)).isoformat()


def _parse_deadline(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _round_expired(state: dict[str, Any]) -> bool:
    if state.get("finished"):
        return False
    deadline = _parse_deadline(state.get("round_deadline"))
    if deadline is None:
        return False
    now = utcnow()
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=now.tzinfo)
    return now >= deadline


def validate_game_code(game_code: str) -> str:
    normalized = game_code.strip().lower()
    if normalized not in PVP_GAMES:
        raise BadRequestError(
            "Unsupported PvP game", code="INVALID_PVP_GAME"
        )
    return normalized


async def _build_quiz_questions(
    db: AsyncSession, count: int
) -> list[dict[str, Any]]:
    players = (
        (
            await db.execute(
                select(PlayerCatalog)
                .where(PlayerCatalog.is_active.is_(True))
                .order_by(PlayerCatalog.id)
            )
        )
        .scalars()
        .all()
    )
    clubs = sorted({player.current_club for player in players})
    if len(players) < count or len(clubs) < 4:
        raise ConflictError(
            "Not enough content for PvP quiz", code="PVP_UNAVAILABLE"
        )

    rng = secrets.SystemRandom()
    selected = rng.sample(list(players), count)
    questions: list[dict[str, Any]] = []
    for player in selected:
        correct_club = player.current_club
        other_clubs = [club for club in clubs if club != correct_club]
        options = [correct_club] + rng.sample(other_clubs, 3)
        rng.shuffle(options)
        questions.append(
            {
                "text": (
                    f"Which club does {player.short_name} play for?"
                ),
                "options": options,
                "correct_index": options.index(correct_club),
            }
        )
    return questions


async def _initial_state(
    db: AsyncSession, game_code: str, players: list[dict[str, str]]
) -> dict[str, Any]:
    scores = {player["user_id"]: 0 for player in players}
    state: dict[str, Any] = {
        "game_code": game_code,
        "players": players,
        "scores": scores,
        "submissions": {},
        "round": 0,
        "total_rounds": TOTAL_ROUNDS,
        "round_seconds": ROUND_SECONDS,
        "round_deadline": _round_deadline(),
        "log": [],
        "finished": False,
    }
    if game_code == "pvp_quiz":
        state["questions"] = await _build_quiz_questions(db, TOTAL_ROUNDS)
    return state


def _player_names(state: dict[str, Any]) -> dict[str, str]:
    return {
        player["user_id"]: player["username"]
        for player in state.get("players", [])
    }


def _public_scores(state: dict[str, Any]) -> dict[str, int]:
    names = _player_names(state)
    return {
        names[user_id]: int(score)
        for user_id, score in state.get("scores", {}).items()
        if user_id in names
    }


def public_match_state(match: PvpMatch) -> dict[str, Any]:
    state = match.state or {}
    finished = match.status == "FINISHED"
    names = _player_names(state)
    submitted = [
        names[user_id]
        for user_id in state.get("submissions", {})
        if user_id in names
    ]
    namespace_candidate = names.get(str(match.winner_user_id))

    data: dict[str, Any] = {
        "match_id": str(match.id),
        "game_code": match.game_code,
        "status": match.status,
        "round": (
            int(state.get("total_rounds", TOTAL_ROUNDS))
            if finished
            else min(
                int(state.get("round", 0)) + 1,
                int(state.get("total_rounds", TOTAL_ROUNDS)),
            )
        ),
        "total_rounds": int(
            state.get("total_rounds", TOTAL_ROUNDS)
        ),
        "players": list(state.get("players", [])),
        "scores": _public_scores(state),
        "submitted": submitted,
        "log": state.get("log", []),
        "finished": finished,
        "winner": namespace_candidate if finished else None,
        "round_seconds": int(
            state.get("round_seconds", ROUND_SECONDS)
        ),
        "round_deadline": (
            None if finished else state.get("round_deadline")
        ),
        "server_time": utcnow().isoformat(),
    }

    if match.game_code == "pvp_quiz" and not finished:
        round_index = int(state.get("round", 0))
        questions = state.get("questions", [])
        if round_index < len(questions):
            question = questions[round_index]
            data["question"] = {
                "text": question["text"],
                "options": question["options"],
            }

    return data


async def _room_read(
    db: AsyncSession, room: PvpRoom
) -> PvpRoomRead:
    members = await repo.list_members(db, room.id)
    match = await repo.get_match_by_room(db, room.id)
    host_username = next(
        (
            user.username
            for member, user in members
            if user.id == room.host_user_id
        ),
        None,
    )
    user_ids = [user.id for _, user in members]
    profiles: dict[UUID, Profile] = {}
    ratings: dict[UUID, int] = {}
    if user_ids:
        profile_rows = (
            (
                await db.execute(
                    select(Profile).where(
                        Profile.user_id.in_(user_ids)
                    )
                )
            )
            .scalars()
            .all()
        )
        profiles = {
            profile.user_id: profile for profile in profile_rows
        }
        rating_rows = (
            await db.execute(
                select(UserRating.user_id, UserRating.rating).where(
                    UserRating.user_id.in_(user_ids),
                    UserRating.game_type_id.is_(None),
                )
            )
        ).all()
        ratings = {
            user_id: int(rating) for user_id, rating in rating_rows
        }
    return PvpRoomRead(
        id=room.id,
        code=room.code,
        game_code=room.game_code,
        status=room.status,
        host_username=host_username,
        members=[
            PvpMemberRead(
                user_id=user.id,
                username=user.username,
                status=member.status,
                ready=member.status == "READY",
                avatar_url=(
                    profiles[user.id].avatar_url
                    if user.id in profiles
                    else None
                ),
                rating=ratings.get(user.id),
            )
            for member, user in members
        ],
        match_id=match.id if match else None,
        match_state=public_match_state(match) if match else None,
        created_at=room.created_at,
        expires_at=room.expires_at,
    )


async def get_room_detail(
    db: AsyncSession, user_id: UUID, room_id: UUID
) -> PvpRoomRead:
    room = await repo.get_room(db, room_id)
    if room is None:
        raise NotFoundError("Room not found")
    member = await repo.get_member(db, room_id, user_id)
    if member is None or member.status == "LEFT":
        raise NotFoundError("Room not found")
    if room.status == "WAITING" and room.expires_at <= utcnow():
        room.status = "EXPIRED"
        await db.commit()
    if room.status == "IN_PROGRESS":
        await resolve_timeout(db, user_id, room_id)
    return await _room_read(db, room)


async def _get_match_for_member(
    db: AsyncSession, user_id: UUID, match_id: UUID
) -> tuple[PvpMatch, list[tuple[PvpMatchPlayer, User]]]:
    match = await repo.get_match(db, match_id)
    if match is None:
        raise NotFoundError("Match not found")
    match_players = await repo.list_match_players(db, match.id)
    if not any(player.user_id == user_id for player, _ in match_players):
        raise NotFoundError("Match not found")
    return match, match_players


async def get_match_detail(
    db: AsyncSession, user_id: UUID, match_id: UUID
) -> dict[str, Any]:
    match, _ = await _get_match_for_member(db, user_id, match_id)
    return public_match_state(match)


async def get_match_result(
    db: AsyncSession, user_id: UUID, match_id: UUID
) -> dict[str, Any]:
    match, match_players = await _get_match_for_member(
        db, user_id, match_id
    )
    data = public_match_state(match)
    data["players_detail"] = [
        {
            "user_id": str(player.user_id),
            "username": user.username,
            "score": player.score,
            "result": player.result,
            "rating_before": player.rating_before,
            "rating_after": player.rating_after,
            "rating_delta": player.rating_delta,
        }
        for player, user in match_players
    ]
    return data


async def _create_room_record(
    db: AsyncSession,
    *,
    game_code: str,
    host_user_id: UUID,
    member_ids: list[UUID],
    status: str,
) -> PvpRoom:
    now = utcnow()
    for _ in range(5):
        room = PvpRoom(
            code=generate_room_code(6),
            game_code=game_code,
            host_user_id=host_user_id,
            status=status,
            expires_at=now + timedelta(minutes=ROOM_TTL_MINUTES),
        )
        db.add(room)
        try:
            await db.flush()
        except IntegrityError:
            await db.rollback()
            continue
        for user_id in member_ids:
            db.add(
                PvpRoomMember(
                    room_id=room.id,
                    user_id=user_id,
                    status="READY" if status == "IN_PROGRESS" else "JOINED",
                    ready_at=now if status == "IN_PROGRESS" else None,
                )
            )
        await db.flush()
        return room
    raise ConflictError("Could not create room", code="ROOM_CREATE_FAILED")


async def create_room(
    db: AsyncSession, user_id: UUID, game_code: str
) -> PvpRoomRead:
    normalized = validate_game_code(game_code)
    room = await _create_room_record(
        db,
        game_code=normalized,
        host_user_id=user_id,
        member_ids=[user_id],
        status="WAITING",
    )
    await db.commit()
    await db.refresh(room)
    return await _room_read(db, room)


async def join_room(
    db: AsyncSession, user_id: UUID, code: str
) -> PvpRoomRead:
    room = await repo.get_room_by_code_for_update(db, code)
    if room is None:
        raise NotFoundError("Room not found")
    if room.status == "WAITING" and room.expires_at <= utcnow():
        room.status = "EXPIRED"
        await db.commit()
    if room.status != "WAITING":
        raise ConflictError(
            "Room is not available", code="ROOM_NOT_AVAILABLE"
        )

    existing = await repo.get_member(db, room.id, user_id)
    if existing is not None and existing.status != "LEFT":
        return await _room_read(db, room)

    members = await repo.list_members(db, room.id)
    if len(members) >= 2:
        raise ConflictError("Room is full", code="ROOM_FULL")

    if existing is None:
        db.add(
            PvpRoomMember(
                room_id=room.id,
                user_id=user_id,
                status="JOINED",
            )
        )
    else:
        existing.status = "JOINED"
        existing.ready_at = None

    await db.commit()
    await db.refresh(room)
    return await _room_read(db, room)


async def _start_match(
    db: AsyncSession,
    room: PvpRoom,
    member_rows: list[tuple[PvpRoomMember, User]],
) -> PvpMatch:
    players = [
        {"user_id": str(user.id), "username": user.username}
        for _, user in member_rows
    ]
    state = await _initial_state(db, room.game_code, players)
    match = PvpMatch(
        room_id=room.id,
        game_code=room.game_code,
        status="IN_PROGRESS",
        state=state,
    )
    db.add(match)
    await db.flush()
    for _, user in member_rows:
        db.add(PvpMatchPlayer(match_id=match.id, user_id=user.id))
    room.status = "IN_PROGRESS"
    await db.flush()
    return match


async def set_ready(
    db: AsyncSession, user_id: UUID, room_id: UUID
) -> tuple[PvpRoomRead, list[dict[str, Any]]]:
    room = await repo.get_room_for_update(db, room_id)
    if room is None:
        raise NotFoundError("Room not found")

    member = await repo.get_member(db, room.id, user_id)
    if member is None or member.status == "LEFT":
        raise NotFoundError("Room not found")

    if room.status == "IN_PROGRESS":
        return await _room_read(db, room), []
    if room.status != "WAITING":
        raise ConflictError(
            "Room is not available", code="ROOM_NOT_AVAILABLE"
        )

    member.status = "READY"
    member.ready_at = utcnow()
    await db.flush()

    member_rows = await repo.list_members(db, room.id)
    events: list[dict[str, Any]] = []
    if len(member_rows) == 2 and all(
        room_member.status == "READY"
        for room_member, _ in member_rows
    ):
        match = await _start_match(db, room, member_rows)
        events.append(
            {
                "type": "match_start",
                "data": {
                    "room_id": str(room.id),
                    "match_id": str(match.id),
                    "state": public_match_state(match),
                },
            }
        )

    await db.commit()
    await db.refresh(room)
    return await _room_read(db, room), events


async def leave_room(
    db: AsyncSession, user_id: UUID, room_id: UUID
) -> None:
    room = await repo.get_room_for_update(db, room_id)
    if room is None:
        raise NotFoundError("Room not found")
    if room.status != "WAITING":
        raise ConflictError(
            "Cannot leave an active match", code="MATCH_IN_PROGRESS"
        )

    member = await repo.get_member(db, room.id, user_id)
    if member is None:
        raise NotFoundError("Room not found")
    member.status = "LEFT"
    await db.flush()

    remaining = await repo.list_members(db, room.id)
    if not remaining:
        room.status = "CANCELLED"
    await db.commit()


async def start_quick_room(
    db: AsyncSession,
    user_a: UUID,
    user_b: UUID,
    game_code: str,
) -> tuple[PvpRoom, PvpMatch, dict[str, dict[str, Any]]]:
    normalized = validate_game_code(game_code)
    users = (
        (
            await db.execute(
                select(User).where(User.id.in_([user_a, user_b]))
            )
        )
        .scalars()
        .all()
    )
    users_by_id = {user.id: user for user in users}
    if len(users_by_id) != 2:
        raise NotFoundError("Player not found")

    room = await _create_room_record(
        db,
        game_code=normalized,
        host_user_id=user_a,
        member_ids=[user_a, user_b],
        status="IN_PROGRESS",
    )
    member_rows = [
        (await repo.get_member(db, room.id, user_a), users_by_id[user_a]),
        (await repo.get_member(db, room.id, user_b), users_by_id[user_b]),
    ]
    match = await _start_match(
        db,
        room,
        [(member, user) for member, user in member_rows if member],
    )
    profiles = {
        profile.user_id: profile
        for profile in (
            (
                await db.execute(
                    select(Profile).where(
                        Profile.user_id.in_([user_a, user_b])
                    )
                )
            )
            .scalars()
            .all()
        )
    }
    game_type = await db.scalar(
        select(GameType).where(GameType.code == normalized)
    )
    ratings: dict[UUID, int] = {}
    if game_type is not None:
        rating_rows = (
            await db.execute(
                select(UserRating.user_id, UserRating.rating).where(
                    UserRating.user_id.in_([user_a, user_b]),
                    UserRating.game_type_id == game_type.id,
                )
            )
        ).all()
        ratings = {
            user_id: int(rating) for user_id, rating in rating_rows
        }

    def opponent_payload(opponent: User) -> dict[str, Any]:
        profile = profiles.get(opponent.id)
        return {
            "user_id": str(opponent.id),
            "username": opponent.username,
            "rating": ratings.get(opponent.id),
            "avatar_url": (
                profile.avatar_url if profile is not None else None
            ),
        }

    await db.commit()
    await db.refresh(room)
    await db.refresh(match)
    return room, match, {
        str(user_a): opponent_payload(users_by_id[user_b]),
        str(user_b): opponent_payload(users_by_id[user_a]),
    }


def _validate_submission(
    game_code: str, state: dict[str, Any], payload: dict[str, Any]
) -> int:
    if game_code == "pvp_penalty":
        sector = payload.get("sector")
        if (
            isinstance(sector, bool)
            or not isinstance(sector, int)
            or sector < 0
            or sector >= 9
        ):
            raise BadRequestError(
                "Sector must be 0..8", code="INVALID_SECTOR"
            )
        return sector

    if game_code == "pvp_quiz":
        option = payload.get("option")
        round_index = int(state.get("round", 0))
        questions = state.get("questions", [])
        if round_index >= len(questions):
            raise BadRequestError(
                "No active question", code="INVALID_ROUND"
            )
        options = questions[round_index]["options"]
        if (
            isinstance(option, bool)
            or not isinstance(option, int)
            or option < 0
            or option >= len(options)
        ):
            raise BadRequestError(
                "Invalid option", code="INVALID_OPTION"
            )
        return option

    raise BadRequestError(
        "Unsupported PvP game", code="INVALID_PVP_GAME"
    )


def _resolve_round(
    game_code: str, state: dict[str, Any]
) -> dict[str, Any]:
    round_index = int(state.get("round", 0))
    scores = dict(state.get("scores", {}))
    submissions = state.get("submissions", {})
    log = list(state.get("log", []))
    players = state.get("players", [])
    names = _player_names(state)

    round_log: dict[str, Any] = {
        "round": round_index + 1,
        "results": [],
    }

    for player in players:
        user_id = player["user_id"]
        timed_out = user_id not in submissions
        if timed_out:
            submission = (
                secrets.randbelow(9)
                if game_code == "pvp_penalty"
                else -1
            )
        else:
            submission = int(submissions[user_id])
        if game_code == "pvp_penalty":
            keeper_sector = secrets.randbelow(9)
            goal = submission != keeper_sector
            if goal:
                scores[user_id] = int(scores.get(user_id, 0)) + 1
            round_log["results"].append(
                {
                    "username": names[user_id],
                    "sector": submission,
                    "keeper_sector": keeper_sector,
                    "goal": goal,
                    "timed_out": timed_out,
                }
            )
        elif game_code == "pvp_quiz":
            question = state["questions"][round_index]
            correct = submission == int(question["correct_index"])
            if correct:
                scores[user_id] = int(scores.get(user_id, 0)) + 1
            round_log["results"].append(
                {
                    "username": names[user_id],
                    "option": submission,
                    "correct_option": int(question["correct_index"]),
                    "correct": correct,
                    "timed_out": timed_out,
                }
            )

    log.append(round_log)
    state["scores"] = scores
    state["submissions"] = {}
    state["round"] = round_index + 1
    state["round_deadline"] = None
    state["log"] = log
    return state


async def _finish_match(
    db: AsyncSession,
    room: PvpRoom,
    match: PvpMatch,
    match_players: list[tuple[PvpMatchPlayer, User]],
    state: dict[str, Any],
) -> dict[str, Any]:
    scores = {
        str(player.user_id): int(
            state["scores"].get(str(player.user_id), 0)
        )
        for player, _ in match_players
    }
    max_score = max(scores.values())
    winners = [
        user_id for user_id, score in scores.items() if score == max_score
    ]
    winner_user_id = (
        UUID(winners[0]) if len(winners) == 1 else None
    )

    now = utcnow()
    match.status = "FINISHED"
    match.winner_user_id = winner_user_id
    match.finished_at = now
    room.status = "FINISHED"
    state["finished"] = True
    state["winner_user_id"] = (
        str(winner_user_id) if winner_user_id else None
    )
    match.state = state

    for player, _ in match_players:
        player.score = scores[str(player.user_id)]
        if winner_user_id is None:
            player.result = "DRAW"
        elif player.user_id == winner_user_id:
            player.result = "WIN"
        else:
            player.result = "LOSS"

    rating_results = [
        rating_service.RatingResult(
            user_id=player.user_id,
            score=(
                0.5
                if winner_user_id is None
                else (1.0 if player.user_id == winner_user_id else 0.0)
            ),
        )
        for player, _ in match_players
    ]
    updates = await rating_service.apply_match_ratings(
        db,
        game_type_code=match.game_code,
        results=rating_results,
        reference_id=match.id,
        idempotency_key=f"pvp:{match.id}",
        commit=False,
    )
    updates_by_user = {update.user_id: update for update in updates}
    for player, _ in match_players:
        update = updates_by_user.get(player.user_id)
        if update is not None:
            player.rating_before = update.rating_before
            player.rating_after = update.rating_after
            player.rating_delta = update.delta

    for player, _ in match_players:
        await quest_service.add_progress(
            db, player.user_id, QuestEventType.PLAY_GAME.value, 1
        )
        if player.score > 0:
            await quest_service.add_progress(
                db,
                player.user_id,
                QuestEventType.SCORE_POINTS.value,
                player.score,
            )
        if winner_user_id is not None and player.user_id == winner_user_id:
            await quest_service.add_progress(
                db, player.user_id, QuestEventType.WIN_GAME.value, 1
            )

    await db.flush()
    for player, _ in match_players:
        await achievement_service.evaluate(db, player.user_id)

    names = _player_names(state)
    logger.info(
        "pvp_match_finished",
        match_id=str(match.id),
        game_code=match.game_code,
        winner=str(winner_user_id) if winner_user_id else None,
        scores=scores,
    )
    return {
        "type": "match_finished",
        "data": {
            "match_id": str(match.id),
            "game_code": match.game_code,
            "scores": _public_scores(state),
            "winner": names.get(str(winner_user_id))
            if winner_user_id
            else None,
            "players": [
                {
                    "username": user.username,
                    "score": player.score,
                    "result": player.result,
                    "rating_delta": player.rating_delta,
                }
                for player, user in match_players
            ],
        },
    }


async def _advance_after_round(
    db: AsyncSession,
    room: PvpRoom,
    match: PvpMatch,
    match_players: list[tuple[PvpMatchPlayer, User]],
    state: dict[str, Any],
) -> list[dict[str, Any]]:
    if int(state["round"]) >= int(state["total_rounds"]):
        return [
            await _finish_match(
                db, room, match, match_players, state
            )
        ]

    state["round_deadline"] = _round_deadline()
    match.state = state
    return [
        {
            "type": "round_result",
            "data": {
                "state": public_match_state(match),
                "log": state["log"][-1],
            },
        }
    ]


async def resolve_timeout(
    db: AsyncSession,
    user_id: UUID,
    room_id: UUID,
) -> PvpActionResult:
    match = await repo.get_match_by_room(db, room_id)
    if match is None:
        raise NotFoundError("Match not found")
    room = await repo.get_room(db, room_id)
    if room is None:
        raise NotFoundError("Room not found")

    match_players = await repo.list_match_players(db, match.id)
    if not any(player.user_id == user_id for player, _ in match_players):
        raise NotFoundError("Match not found")
    if match.status != "IN_PROGRESS" or not _round_expired(
        match.state or {}
    ):
        current_state = public_match_state(match)
        await db.commit()
        return PvpActionResult(events=[], state=current_state)

    match = await repo.get_match_by_room(
        db, room_id, for_update=True
    )
    if match is None:
        raise NotFoundError("Match not found")
    state = copy.deepcopy(match.state or {})
    if not _round_expired(state):
        current_state = public_match_state(match)
        await db.commit()
        return PvpActionResult(events=[], state=current_state)

    state = _resolve_round(match.game_code, state)
    events = await _advance_after_round(
        db, room, match, match_players, state
    )
    await db.commit()
    await db.refresh(match)
    return PvpActionResult(
        events=events, state=public_match_state(match)
    )


async def submit_action(
    db: AsyncSession,
    user_id: UUID,
    room_id: UUID,
    payload: dict[str, Any],
) -> PvpActionResult:
    match = await repo.get_match_by_room(db, room_id, for_update=True)
    if match is None:
        raise NotFoundError("Match not found")
    room = await repo.get_room(db, room_id)
    if room is None:
        raise NotFoundError("Room not found")

    match_players = await repo.list_match_players(db, match.id)
    if not any(player.user_id == user_id for player, _ in match_players):
        raise NotFoundError("Match not found")

    if match.status != "IN_PROGRESS":
        return PvpActionResult(
            events=[], state=public_match_state(match)
        )

    state = copy.deepcopy(match.state or {})
    if _round_expired(state):
        state = _resolve_round(match.game_code, state)
        events = await _advance_after_round(
            db, room, match, match_players, state
        )
        await db.commit()
        await db.refresh(match)
        return PvpActionResult(
            events=events, state=public_match_state(match)
        )

    user_key = str(user_id)
    submissions = dict(state.get("submissions", {}))
    if user_key in submissions:
        return PvpActionResult(
            events=[], state=public_match_state(match)
        )

    value = _validate_submission(match.game_code, state, payload)
    submissions[user_key] = value
    state["submissions"] = submissions

    if len(submissions) < len(match_players):
        match.state = state
        await db.commit()
        public = public_match_state(match)
        username = _player_names(state).get(user_key, "Player")
        return PvpActionResult(
            events=[
                {
                    "type": "submission_received",
                    "data": {"username": username},
                },
                {"type": "state", "data": public},
            ],
            state=public,
        )

    state = _resolve_round(match.game_code, state)
    events = await _advance_after_round(
        db, room, match, match_players, state
    )

    await db.commit()
    return PvpActionResult(
        events=events, state=public_match_state(match)
    )
