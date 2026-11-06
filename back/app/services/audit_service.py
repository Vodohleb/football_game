from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.modules.admin.models import AuditLog

logger = get_logger(__name__)


async def log_action(
    db: AsyncSession,
    *,
    admin_user_id: UUID | None,
    action: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        admin_user_id=admin_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
    )
    db.add(entry)
    await db.flush()
    logger.info(
        "admin_action",
        admin_user_id=str(admin_user_id) if admin_user_id else None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    return entry
