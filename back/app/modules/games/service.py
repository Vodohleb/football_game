from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import GameSessionStatus, QuestEventType
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    GameLimitError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.modules.achievements import service as achievement_service
from app.modules.games import repository as repo
from app.modules.games.config import GameTypeConfig
from app.modules.games.minigames.draft_config import (
    CAPTAIN_BONUS_ORDER,
    CAPTAIN_BONUSES,
    CHALLENGES,
    DIFFICULTIES,
    DRAFT_MODES,
)
from app.modules.games.minigames.registry import get_handler
from app.modules.games.models import GameResult, GameSession, GameType
from app.modules.games.schemas import (
    DraftChallengeRead,
    GameActionRequest,
    GameActionResponse,
    GameCompleteRequest,
    GameResultRead,
    GameSessionStartRead,
    GameTypeRead,
)
from app.modules.quests import service as quest_service
from app.services import anti_cheat_service, reward_service
from app.utils.time import utcnow

logger = get_logger(__name__)


def _config(game_type: GameType) -> GameTypeConfig:
    try:
        return GameTypeConfig.model_validate(game_type.config or {})
    except ValidationError as exc:
        raise ConflictError(
            "Game configuration is invalid", code="GAME_UNAVAILABLE"
        ) from exc


def _handler_for(game_type: GameType):
    config = _config(game_type)
    if not config.minigame:
        return None

    handler = get_handler(game_type.code)
    if handler is None:
        raise ConflictError(
            "Game handler is not available", code="GAME_UNAVAILABLE"
        )
    return handler


def calculate_rewards(
    config: GameTypeConfig, score: int
) -> tuple[int, int]:
    coins = config.reward_coins + int(score * config.coins_per_point)
    if config.max_coins is not None:
        coins = min(coins, config.max_coins)

    xp = config.reward_xp + int(score * config.xp_per_point)
    if config.max_xp is not None:
        xp = min(xp, config.max_xp)

    return max(coins, 0), max(xp, 0)


def list_draft_challenges() -> list[DraftChallengeRead]:
    return [
        DraftChallengeRead(
            code=challenge.code,
            title=challenge.title,
            description=challenge.description,
            rule=challenge.rule,
            target=challenge.target,
        )
        for challenge in CHALLENGES.values()
    ]


def draft_public_config() -> dict[str, Any]:
    return {
        "modes": list(DRAFT_MODES),
        "difficulties": [
            {
                "code": code,
                "label": config["label"],
                "description": config["description"],
                "reward_multiplier": config["reward_multiplier"],
            }
            for code, config in DIFFICULTIES.items()
        ],
        "captain_bonuses": [
            {
                "code": code,
                "label": CAPTAIN_BONUSES[code]["label"],
                "description": CAPTAIN_BONUSES[code]["description"],
            }
            for code in CAPTAIN_BONUS_ORDER
        ],
        "challenges": [
            challenge.model_dump(mode="json")
            for challenge in list_draft_challenges()
        ],
    }


async def list_games(db: AsyncSession) -> list[GameTypeRead]:
    game_types = await repo.list_active_game_types(db)
    games: list[GameTypeRead] = []
    for game_type in game_types:
        config = _config(game_type)
        if config.pvp:
            continue
        games.append(GameTypeRead.model_validate(game_type))
    return games


async def start_session(
    db: AsyncSession,
    user_id: UUID,
    game_code: str,
    mode: str | None = None,
    formation: str | None = None,
    difficulty: str | None = None,
    challenge: str | None = None,
) -> GameSessionStartRead:
    game_type = await repo.get_game_type_by_code(db, game_code)
    if game_type is None or not game_type.is_active:
        raise NotFoundError("Game not found")

    config = _config(game_type)
    handler = _handler_for(game_type)
    normalized_mode = handler.normalize_mode(mode) if handler else mode
    now = utcnow()

    await repo.expire_stale_sessions_for_user_game(
        db,
        user_id=user_id,
        game_type_id=game_type.id,
        now=now,
    )

    # A player must never run two matches of the same mode at once. If a live
    # session exists (second tab, stale frontend store, double request), return
    # it instead of creating a parallel match.
    active_session = await repo.get_active_session_for_user_game(
        db,
        user_id=user_id,
        game_type_id=game_type.id,
    )
    if active_session is not None:
        return GameSessionStartRead(
            session_id=active_session.id,
            game=GameTypeRead.model_validate(game_type),
            mode=active_session.mode,
            status=active_session.status,
            started_at=active_session.started_at,
            expires_at=active_session.expires_at,
            time_limit_seconds=config.time_limit_seconds,
            server_time=now,
            state=(
                handler.public_state(active_session.state)
                if handler
                else None
            ),
        )

    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Daily Draft is a once-per-day rated challenge. Abandoned sessions do not
    # consume the attempt; only a completed run does.
    if game_code == "draft" and normalized_mode == "daily":
        completed_daily = await repo.count_completed_results_since(
            db,
            user_id=user_id,
            game_type_id=game_type.id,
            since=day_start,
            mode="daily",
        )
        if completed_daily >= 1:
            retry_after = max(
                0,
                int((day_start + timedelta(days=1) - now).total_seconds()),
            )
            raise GameLimitError(
                details={
                    "limit": 1,
                    "mode": "daily",
                    "retry_after_seconds": retry_after,
                }
            )

    if config.daily_attempts is not None:
        attempts = await repo.count_sessions_since(
            db,
            user_id=user_id,
            game_type_id=game_type.id,
            since=day_start,
        )
        if attempts >= config.daily_attempts:
            retry_after = max(
                0,
                int(
                    (
                        day_start + timedelta(days=1) - now
                    ).total_seconds()
                ),
            )
            raise GameLimitError(
                details={
                    "limit": config.daily_attempts,
                    "retry_after_seconds": retry_after,
                }
            )

    handler_options = {
        "formation": formation,
        "difficulty": difficulty,
        "challenge": challenge,
    }
    state = (
        await handler.create_initial_state(
            db, user_id, normalized_mode, handler_options
        )
        if handler and normalized_mode is not None
        else {}
    )

    session = GameSession(
        user_id=user_id,
        game_type_id=game_type.id,
        mode=normalized_mode,
        state=state,
        status=GameSessionStatus.STARTED.value,
        started_at=now,
        expires_at=now + timedelta(seconds=config.time_limit_seconds),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return GameSessionStartRead(
        session_id=session.id,
        game=GameTypeRead.model_validate(game_type),
        mode=normalized_mode,
        status=session.status,
        started_at=session.started_at,
        expires_at=session.expires_at,
        time_limit_seconds=config.time_limit_seconds,
        server_time=now,
        state=handler.public_state(state) if handler else None,
    )


def _result_read(
    result: GameResult,
    session: GameSession,
    game_type: GameType,
    *,
    replayed: bool,
) -> GameResultRead:
    return GameResultRead(
        session_id=session.id,
        game_code=game_type.code,
        game_name=game_type.name,
        status=session.status,
        score=result.score,
        coins_earned=result.coins_earned,
        xp_earned=result.xp_earned,
        duration_seconds=session.duration_seconds or 0,
        completed_at=session.completed_at or result.created_at,
        result_data=result.result_data,
        replayed=replayed,
    )


async def complete_session(
    db: AsyncSession,
    user_id: UUID,
    session_id: UUID,
    payload: GameCompleteRequest,
    *,
    allow_handler_games: bool = False,
) -> GameResultRead:
    session = await repo.get_session_for_update(db, user_id, session_id)
    if session is None:
        raise NotFoundError("Session not found")

    game_type = await repo.get_game_type_by_id(db, session.game_type_id)
    if game_type is None:
        raise NotFoundError("Game not found")

    handler = _handler_for(game_type)
    if handler is not None and not allow_handler_games:
        raise BadRequestError(
            "Complete this game through its actions",
            code="GAME_ACTIONS_REQUIRED",
        )

    existing_result = await repo.get_result_by_session(db, session.id)
    if existing_result is not None:
        return _result_read(
            existing_result, session, game_type, replayed=True
        )

    if session.status == GameSessionStatus.EXPIRED.value:
        raise ConflictError("Session has expired", code="SESSION_EXPIRED")

    if session.status != GameSessionStatus.STARTED.value:
        raise ConflictError(
            "Session cannot be completed", code="SESSION_ALREADY_COMPLETED"
        )

    now = utcnow()
    if session.expires_at <= now:
        session.status = GameSessionStatus.EXPIRED.value
        await db.commit()
        raise ConflictError("Session has expired", code="SESSION_EXPIRED")

    config = _config(game_type)
    if payload.score > config.max_score:
        raise BadRequestError(
            "Score exceeds the maximum allowed value",
            code="INVALID_SCORE",
            details={"max_score": config.max_score},
        )

    duration_seconds = max(
        0, int((now - session.started_at).total_seconds())
    )
    duration_seconds = min(duration_seconds, config.time_limit_seconds)

    await anti_cheat_service.check_game_completion(
        db,
        user_id=user_id,
        game_code=game_type.code,
        score=payload.score,
        duration_seconds=duration_seconds,
        max_score=config.max_score,
    )

    coins, xp = calculate_rewards(config, payload.score)
    result_data = dict(payload.result_data or {})
    if handler is not None:
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        completed_today = 0
        if game_type.code == "draft":
            completed_today = await repo.count_completed_results_since(
                db,
                user_id=user_id,
                game_type_id=game_type.id,
                since=day_start,
            )
        coins_mult, xp_mult = handler.reward_multiplier(
            session.state, daily_completed=completed_today
        )
        coins = max(0, int(round(coins * coins_mult)))
        xp = max(0, int(round(xp * xp_mult)))
        if game_type.code == "draft":
            result_data["reward_multiplier"] = {
                "coins": round(coins_mult, 3),
                "xp": round(xp_mult, 3),
                "completed_today": completed_today,
            }

    if coins > 0 or xp > 0:
        await reward_service.grant_game_rewards(
            db,
            user_id,
            coins=coins,
            xp=xp,
            reference_id=session.id,
            idempotency_key=f"game:{session.id}",
            description=f"Game reward: {game_type.code}",
        )

    await repo.increment_total_games(db, user_id)

    session.status = GameSessionStatus.COMPLETED.value
    session.completed_at = now
    session.score = payload.score
    session.duration_seconds = duration_seconds

    result = GameResult(
        user_id=user_id,
        game_type_id=game_type.id,
        session_id=session.id,
        score=payload.score,
        coins_earned=coins,
        xp_earned=xp,
        result_data=result_data,
    )
    db.add(result)
    await quest_service.add_progress(
        db, user_id, QuestEventType.PLAY_GAME.value, 1
    )
    if payload.score > 0:
        await quest_service.add_progress(
            db,
            user_id,
            QuestEventType.SCORE_POINTS.value,
            payload.score,
        )
    await db.flush()
    await achievement_service.evaluate(db, user_id)
    await db.commit()

    logger.info(
        "game_completed",
        user_id=str(user_id),
        session_id=str(session.id),
        game_code=game_type.code,
        score=payload.score,
        coins=coins,
        xp=xp,
    )
    await db.refresh(result)

    return _result_read(result, session, game_type, replayed=False)


async def handle_action(
    db: AsyncSession,
    user_id: UUID,
    session_id: UUID,
    payload: GameActionRequest,
) -> GameActionResponse:
    session = await repo.get_session_for_update(db, user_id, session_id)
    if session is None:
        raise NotFoundError("Session not found")

    game_type = await repo.get_game_type_by_id(db, session.game_type_id)
    if game_type is None:
        raise NotFoundError("Game not found")

    handler = _handler_for(game_type)
    if handler is None:
        raise BadRequestError(
            "This game does not support actions",
            code="GAME_ACTION_NOT_SUPPORTED",
        )

    if session.status == GameSessionStatus.EXPIRED.value:
        raise ConflictError("Session has expired", code="SESSION_EXPIRED")
    if session.status != GameSessionStatus.STARTED.value:
        raise ConflictError(
            "Session is not active", code="SESSION_NOT_ACTIVE"
        )

    now = utcnow()
    if session.expires_at <= now:
        session.status = GameSessionStatus.EXPIRED.value
        await db.commit()
        raise ConflictError("Session has expired", code="SESSION_EXPIRED")

    outcome = await handler.handle_action(
        db, session, payload.action, payload.payload
    )
    session.state = outcome.state
    public_state = handler.public_state(outcome.state)

    if not outcome.finished:
        await db.commit()
        return GameActionResponse(
            session_id=session.id,
            game_code=game_type.code,
            status=GameSessionStatus.STARTED.value,
            finished=False,
            message=outcome.message,
            state=public_state,
            result=None,
        )

    config = _config(game_type)
    score = min(handler.final_score(outcome.state), config.max_score)
    result = await complete_session(
        db,
        user_id,
        session_id,
        GameCompleteRequest(
            score=score,
            result_data=handler.result_data(outcome.state),
        ),
        allow_handler_games=True,
    )

    return GameActionResponse(
        session_id=session.id,
        game_code=game_type.code,
        status=GameSessionStatus.COMPLETED.value,
        finished=True,
        message=outcome.message,
        state=public_state,
        result=result,
    )


async def expire_stale_sessions(
    db: AsyncSession, now: datetime | None = None
) -> int:
    count = await repo.expire_stale_sessions(db, now or utcnow())
    await db.commit()
    return count
