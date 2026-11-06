from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.admin.models import AntiCheatEvent


async def log_event(
    db: AsyncSession,
    *,
    user_id: UUID | None,
    event_type: str,
    severity: str,
    details: dict[str, Any] | None = None,
) -> AntiCheatEvent:
    event = AntiCheatEvent(
        user_id=user_id,
        event_type=event_type,
        severity=severity,
        details=details or {},
    )
    db.add(event)
    await db.flush()
    return event


async def check_game_completion(
    db: AsyncSession,
    *,
    user_id: UUID,
    game_code: str,
    score: int,
    duration_seconds: int,
    max_score: int,
) -> AntiCheatEvent | None:
    if duration_seconds >= settings.anti_cheat_min_game_seconds:
        return None

    severity = (
        "HIGH"
        if max_score > 0 and score >= int(max_score * 0.9)
        else "MEDIUM"
    )
    return await log_event(
        db,
        user_id=user_id,
        event_type="FAST_GAME_COMPLETION",
        severity=severity,
        details={
            "game_code": game_code,
            "score": score,
            "duration_seconds": duration_seconds,
            "min_duration_seconds": settings.anti_cheat_min_game_seconds,
        },
    )
