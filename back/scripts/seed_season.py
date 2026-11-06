import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers all ORM mappers)
from app.core.database import SessionFactory
from app.services.rating_service import ensure_active_season


async def seed_active_season(db: AsyncSession):
    season = await ensure_active_season(db, commit=False)
    await db.commit()
    return season


async def _main() -> None:
    async with SessionFactory() as db:
        season = await seed_active_season(db)
    print(f"Active season ready: {season.name}")


if __name__ == "__main__":
    asyncio.run(_main())
