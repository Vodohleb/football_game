import asyncio
import os

from sqlalchemy import select

import app.models  # noqa: F401
from app.core.constants import AccountStatus, UserRole
from app.core.database import SessionFactory
from app.modules.auth import service as auth_service
from app.modules.auth.schemas import RegisterRequest
from app.modules.users.models import User


async def seed_admin(db) -> User:
    email = os.environ.get("ADMIN_EMAIL", "admin@example.com").strip().lower()
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "Admin12345!")

    user = await db.scalar(select(User).where(User.email == email))
    if user is None:
        await auth_service.register(
            db,
            RegisterRequest(
                email=email,
                username=username,
                password=password,
            ),
        )
        user = await db.scalar(select(User).where(User.email == email))

    if user is None:
        raise RuntimeError("Failed to create admin user")

    user.role = UserRole.SUPERADMIN.value
    user.status = AccountStatus.ACTIVE.value
    user.email_verified = True
    await db.commit()
    await db.refresh(user)
    return user


async def _main() -> None:
    async with SessionFactory() as db:
        user = await seed_admin(db)
    print(f"Superadmin ready: {user.email}")


if __name__ == "__main__":
    asyncio.run(_main())
