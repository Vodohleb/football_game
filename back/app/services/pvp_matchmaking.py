import asyncio
import json
from collections.abc import Awaitable
from typing import Any, cast
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.redis import redis_client
from app.modules.games.models import GameType
from app.modules.pvp import service as pvp_service
from app.modules.pvp.schemas import PvpQuickMatchRead
from app.services import rating_service
from app.utils.time import utcnow

QUEUE_PREFIX = "pvp:queue:"
TIME_PREFIX = "pvp:queue:time:"
LOCK_PREFIX = "pvp:lock:"
MATCHED_PREFIX = "pvp:matched:"

STALE_SECONDS = 120
MATCHED_TTL_SECONDS = 300
RATING_RANGE = 200


def _queue_key(game_code: str) -> str:
    return f"{QUEUE_PREFIX}{game_code}"


def _time_key(game_code: str) -> str:
    return f"{TIME_PREFIX}{game_code}"


def _lock_key(game_code: str) -> str:
    return f"{LOCK_PREFIX}{game_code}"


def _matched_key(user_id: UUID) -> str:
    return f"{MATCHED_PREFIX}{user_id}"


async def _redis_await(value: Any) -> Any:
    return await cast(Awaitable[Any], value)


async def _acquire_lock(game_code: str) -> bool:
    key = _lock_key(game_code)
    for _ in range(20):
        if await redis_client.set(key, "1", nx=True, ex=5):
            return True
        await asyncio.sleep(0.05)
    return False


async def _release_lock(game_code: str) -> None:
    await redis_client.delete(_lock_key(game_code))


async def _cleanup_stale(game_code: str) -> None:
    queue_key = _queue_key(game_code)
    time_key = _time_key(game_code)
    now = utcnow().timestamp()
    members = await redis_client.zrange(queue_key, 0, -1)
    for member in members:
        joined = await _redis_await(
            redis_client.hget(time_key, member)
        )
        if joined is None:
            await redis_client.zrem(queue_key, member)
            continue
        try:
            joined_at = float(joined)
        except ValueError:
            joined_at = 0
        if now - joined_at > STALE_SECONDS:
            await redis_client.zrem(queue_key, member)
            await _redis_await(redis_client.hdel(time_key, member))


def _matched_from_payload(payload: dict) -> PvpQuickMatchRead:
    opponent_user_id = payload.get("opponent_user_id")
    return PvpQuickMatchRead(
        matched=True,
        room_id=UUID(payload["room_id"]),
        match_id=UUID(payload["match_id"]),
        opponent_username=payload.get("opponent_username"),
        opponent_user_id=(
            UUID(opponent_user_id) if opponent_user_id else None
        ),
        opponent_rating=payload.get("opponent_rating"),
        opponent_avatar_url=payload.get("opponent_avatar_url"),
        message="Match found",
    )


async def _get_matched(user_id: UUID) -> PvpQuickMatchRead | None:
    raw = await redis_client.get(_matched_key(user_id))
    if raw is None:
        return None
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return _matched_from_payload(payload)


async def quick_match(
    db: AsyncSession, user_id: UUID, game_code: str
) -> PvpQuickMatchRead:
    normalized = pvp_service.validate_game_code(game_code)

    matched = await _get_matched(user_id)
    if matched is not None:
        return matched

    if not await _acquire_lock(normalized):
        raise ConflictError(
            "Matchmaking is busy, try again", code="MATCHMAKING_BUSY"
        )

    try:
        await _cleanup_stale(normalized)

        game_type = await db.scalar(
            select(GameType).where(
                GameType.code == normalized,
                GameType.is_active.is_(True),
            )
        )
        if game_type is None:
            raise NotFoundError("Game not found")

        rating_row = await rating_service.get_or_create_user_rating(
            db, user_id, game_type.id, commit=True
        )
        rating = rating_row.rating

        queue_key = _queue_key(normalized)
        time_key = _time_key(normalized)
        candidates = await redis_client.zrangebyscore(
            queue_key, rating - RATING_RANGE, rating + RATING_RANGE
        )
        opponents = [
            candidate for candidate in candidates if candidate != str(user_id)
        ]

        if opponents:
            opponent_id = UUID(opponents[0])
            await redis_client.zrem(queue_key, str(user_id), str(opponent_id))
            await _redis_await(
                redis_client.hdel(
                    time_key, str(user_id), str(opponent_id)
                )
            )

            room, match, opponent_names = await pvp_service.start_quick_room(
                db, user_id, opponent_id, normalized
            )
            opponent_a = opponent_names[str(user_id)]
            opponent_b = opponent_names[str(opponent_id)]
            payload_a = {
                "room_id": str(room.id),
                "match_id": str(match.id),
                "opponent_username": opponent_a["username"],
                "opponent_user_id": opponent_a["user_id"],
                "opponent_rating": opponent_a["rating"],
                "opponent_avatar_url": opponent_a["avatar_url"],
            }
            payload_b = {
                "room_id": str(room.id),
                "match_id": str(match.id),
                "opponent_username": opponent_b["username"],
                "opponent_user_id": opponent_b["user_id"],
                "opponent_rating": opponent_b["rating"],
                "opponent_avatar_url": opponent_b["avatar_url"],
            }
            await redis_client.set(
                _matched_key(user_id),
                json.dumps(payload_a),
                ex=MATCHED_TTL_SECONDS,
            )
            await redis_client.set(
                _matched_key(opponent_id),
                json.dumps(payload_b),
                ex=MATCHED_TTL_SECONDS,
            )
            return _matched_from_payload(payload_a)

        await redis_client.zadd(queue_key, {str(user_id): rating})
        await _redis_await(
            redis_client.hset(
                time_key, str(user_id), str(utcnow().timestamp())
            )
        )
        position = await redis_client.zrank(queue_key, str(user_id))
        return PvpQuickMatchRead(
            matched=False,
            queue_position=(position + 1) if position is not None else None,
            waiting_seconds=0,
            message="Queued for matchmaking",
        )
    finally:
        await _release_lock(normalized)


async def quick_match_status(
    user_id: UUID, game_code: str
) -> PvpQuickMatchRead:
    normalized = pvp_service.validate_game_code(game_code)
    matched = await _get_matched(user_id)
    if matched is not None:
        return matched

    queue_key = _queue_key(normalized)
    time_key = _time_key(normalized)
    rating = await redis_client.zscore(queue_key, str(user_id))
    if rating is not None:
        joined = await _redis_await(
            redis_client.hget(time_key, str(user_id))
        )
        now = utcnow().timestamp()
        try:
            joined_at = float(joined) if joined is not None else now
        except ValueError:
            joined_at = now
        if now - joined_at > STALE_SECONDS:
            await redis_client.zrem(queue_key, str(user_id))
            await _redis_await(redis_client.hdel(time_key, str(user_id)))
            return PvpQuickMatchRead(
                matched=False, message="Queue entry expired"
            )
        position = await redis_client.zrank(queue_key, str(user_id))
        return PvpQuickMatchRead(
            matched=False,
            queue_position=(position + 1) if position is not None else None,
            waiting_seconds=int(now - joined_at),
            message="Waiting for an opponent",
        )

    return PvpQuickMatchRead(matched=False, message="Not in queue")


async def cancel_quick_match(
    user_id: UUID, game_code: str
) -> PvpQuickMatchRead:
    normalized = pvp_service.validate_game_code(game_code)
    matched = await _get_matched(user_id)
    if matched is not None:
        return matched

    queue_key = _queue_key(normalized)
    time_key = _time_key(normalized)
    await redis_client.zrem(queue_key, str(user_id))
    await _redis_await(redis_client.hdel(time_key, str(user_id)))
    return PvpQuickMatchRead(
        matched=False, message="Removed from matchmaking queue"
    )
