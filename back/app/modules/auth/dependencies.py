from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AccountStatus, TokenType, UserRole
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import InvalidTokenError, decode_token
from app.modules.auth.repository import get_user_by_id
from app.modules.users.models import User

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Authentication required")

    try:
        payload = decode_token(credentials.credentials, TokenType.ACCESS)
        user_id = UUID(str(payload.get("sub")))
    except (InvalidTokenError, ValueError, TypeError) as exc:
        raise UnauthorizedError("Invalid or expired token") from exc

    user = await get_user_by_id(db, user_id)
    if user is None:
        raise UnauthorizedError("Invalid or expired token")
    if user.status != AccountStatus.ACTIVE.value:
        raise ForbiddenError("Account is not active")
    return user


def require_roles(*roles: UserRole):
    allowed = {role.value for role in roles}

    async def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise ForbiddenError("Insufficient permissions")
        return current_user

    return _dependency
