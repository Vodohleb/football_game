import time
import uuid

import structlog
from fastapi import Request
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.core.config import settings
from app.core.logging import get_logger
from app.core.redis import redis_client
from app.core.responses import error

logger = get_logger(__name__)

RATE_LIMIT_SKIP_PREFIXES = (
    "/health",
    "/api/v1/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/api/v1/ws",
)


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get(settings.request_id_header) or uuid.uuid4().hex
        request.state.request_id = request_id

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        try:
            response = await call_next(request)
        finally:
            structlog.contextvars.clear_contextvars()

        response.headers[settings.request_id_header] = request_id
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                length = int(content_length)
            except ValueError:
                length = None
            if length is not None and length > settings.max_request_size_bytes:
                return JSONResponse(
                    status_code=413,
                    content=error(
                        "REQUEST_TOO_LARGE",
                        "Request body exceeds the allowed size",
                        {"max_bytes": settings.max_request_size_bytes},
                    ),
                )
        return await call_next(request)


class AccessLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        started_at = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            logger.exception(
                "request_failed",
                method=request.method,
                path=request.url.path,
                duration_ms=duration_ms,
            )
            raise

        duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
            request_id=getattr(request.state, "request_id", None),
        )
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        headers = response.headers
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "no-referrer")
        headers.setdefault("X-XSS-Protection", "0")
        headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        headers.setdefault(
            "Content-Security-Policy", "frame-ancestors 'none'"
        )
        if settings.is_production:
            headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response


class GlobalRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if (
            settings.environment == "testing"
            or settings.global_rate_limit <= 0
            or request.url.path.startswith(RATE_LIMIT_SKIP_PREFIXES)
        ):
            return await call_next(request)

        forwarded_for = request.headers.get("x-forwarded-for", "")
        client_ip = (
            request.headers.get("x-real-ip")
            or (forwarded_for.split(",")[0].strip() if forwarded_for else None)
            or (request.client.host if request.client else "unknown")
        )
        window = int(time.time()) // max(settings.global_rate_window_seconds, 1)
        key = f"rl:http:{client_ip}:{window}"

        try:
            count = await redis_client.incr(key)
            if count == 1:
                await redis_client.expire(
                    key, settings.global_rate_window_seconds
                )
            if count > settings.global_rate_limit:
                ttl = await redis_client.ttl(key)
                retry_after = max(int(ttl or 0), 0)
                return JSONResponse(
                    status_code=429,
                    content=error(
                        "RATE_LIMITED",
                        "Too many requests",
                        {"retry_after_seconds": retry_after},
                    ),
                    headers={"Retry-After": str(retry_after)},
                )
        except RedisError:
            logger.warning("global_rate_limit_unavailable", key=key)

        return await call_next(request)
