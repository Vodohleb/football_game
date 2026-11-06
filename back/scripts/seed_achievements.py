import asyncio
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401
from app.core.database import SessionFactory
from app.modules.achievements.models import Achievement

DEMO_ACHIEVEMENTS: list[dict[str, Any]] = [
    {
        "code": "first_game",
        "title": "First Kick",
        "description": "Complete your first game.",
        "condition_type": "GAMES_PLAYED",
        "condition_value": 1,
        "reward_coins": 100,
        "reward_xp": 50,
    },
    {
        "code": "games_10",
        "title": "Regular Starter",
        "description": "Complete 10 games.",
        "condition_type": "GAMES_PLAYED",
        "condition_value": 10,
        "reward_coins": 500,
        "reward_xp": 200,
    },
    {
        "code": "games_50",
        "title": "Veteran",
        "description": "Complete 50 games.",
        "condition_type": "GAMES_PLAYED",
        "condition_value": 50,
        "reward_coins": 1500,
        "reward_xp": 500,
    },
    {
        "code": "score_1000",
        "title": "Point Machine",
        "description": "Score 1000 points in total.",
        "condition_type": "SCORE_POINTS",
        "condition_value": 1000,
        "reward_coins": 300,
        "reward_xp": 150,
    },
    {
        "code": "packs_10",
        "title": "Pack Opener",
        "description": "Open 10 packs.",
        "condition_type": "PACKS_OPENED",
        "condition_value": 10,
        "reward_coins": 500,
        "reward_xp": 200,
    },
    {
        "code": "packs_50",
        "title": "Collector",
        "description": "Open 50 packs.",
        "condition_type": "PACKS_OPENED",
        "condition_value": 50,
        "reward_coins": 1500,
        "reward_xp": 500,
    },
    {
        "code": "pvp_first_win",
        "title": "First Victory",
        "description": "Win your first PvP match.",
        "condition_type": "PVP_WINS",
        "condition_value": 1,
        "reward_coins": 200,
        "reward_xp": 100,
    },
    {
        "code": "pvp_wins_10",
        "title": "Arena Champion",
        "description": "Win 10 PvP matches.",
        "condition_type": "PVP_WINS",
        "condition_value": 10,
        "reward_coins": 1000,
        "reward_xp": 400,
    },
]


async def seed_demo_achievements(db: AsyncSession) -> None:
    for spec in DEMO_ACHIEVEMENTS:
        code = str(spec["code"])
        achievement = await db.scalar(
            select(Achievement).where(Achievement.code == code)
        )
        if achievement is None:
            achievement = Achievement(**spec)
            db.add(achievement)
            await db.flush()
        else:
            for field, value in spec.items():
                setattr(achievement, field, value)
    await db.commit()


async def _main() -> None:
    async with SessionFactory() as db:
        await seed_demo_achievements(db)
    print("Demo achievements seeded")


if __name__ == "__main__":
    asyncio.run(_main())
