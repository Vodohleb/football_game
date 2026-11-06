import json

from redis.exceptions import RedisError

from app.core.config import settings
from app.core.logging import get_logger
from app.core.redis import redis_client

logger = get_logger(__name__)

CACHE_PREFIX = "lb:"


async def get_cached(key: str) -> dict | None:
    try:
        raw = await redis_client.get(key)
    except RedisError:
        logger.warning("leaderboard_cache_unavailable", key=key)
        return None
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


async def set_cached(key: str, payload: dict) -> None:
    try:
        await redis_client.setex(
            key,
            settings.leaderboard_cache_ttl_seconds,
            json.dumps(payload, default=str),
        )
    except RedisError:
        logger.warning("leaderboard_cache_write_failed", key=key)


async def invalidate_leaderboards() -> None:
    try:
        keys = [
            key
            async for key in redis_client.scan_iter(
                match=f"{CACHE_PREFIX}*"
            )
        ]
        if keys:
            await redis_client.delete(*keys)
    except RedisError:
        logger.warning("leaderboard_cache_invalidation_failed")
