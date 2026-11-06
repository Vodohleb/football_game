import asyncio
from collections.abc import Awaitable

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import __version__
from app.core.config import settings
from app.core.database import check_database
from app.core.redis import check_redis
from app.core.responses import error, success

router = APIRouter(tags=["health"])

READINESS_TIMEOUT_SECONDS = 2.0


async def _run_check(name: str, check: Awaitable[bool]) -> tuple[str, bool]:
    try:
        await asyncio.wait_for(check, timeout=READINESS_TIMEOUT_SECONDS)
    except Exception:
        return name, False
    return name, True


@router.get("/health")
@router.get("/health/live")
async def liveness() -> dict:
    return success(
        {
            "status": "ok",
            "app": settings.app_name,
            "version": __version__,
            "environment": settings.environment,
        }
    )


@router.get("/health/ready")
async def readiness():
    results = await asyncio.gather(
        _run_check("database", check_database()),
        _run_check("redis", check_redis()),
    )
    checks = dict(results)

    if all(checks.values()):
        return success({"status": "ready", "checks": checks})

    return JSONResponse(
        status_code=503,
        content=error(
            "SERVICE_UNAVAILABLE",
            "Service dependencies are not ready",
            checks,
        ),
    )
