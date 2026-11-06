from redis.exceptions import RedisError

from app.core.exceptions import RateLimitError
from app.core.logging import get_logger
from app.core.redis import redis_client

logger = get_logger(__name__)


async def enforce_rate_limit(key: str, limit: int, window_seconds: int) -> None:
    if limit <= 0:
        return

    redis_key = f"rl:{key}"
    try:
        count = await redis_client.incr(redis_key)
        if count == 1:
            await redis_client.expire(redis_key, window_seconds)
        if count > limit:
            ttl = await redis_client.ttl(redis_key)
            raise RateLimitError(
                details={"retry_after_seconds": max(ttl, 0)},
            )
    except RedisError:
        logger.warning("rate_limit_unavailable", key=redis_key)
