import asyncio
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401
from app.core.database import SessionFactory
from app.modules.quests.models import Quest

DEMO_QUESTS: list[dict[str, Any]] = [
    {
        "code": "daily_play_1",
        "title": "Play 1 game",
        "description": "Complete any game session.",
        "event_type": "PLAY_GAME",
        "target_value": 1,
        "reward_coins": 50,
        "reward_xp": 20,
        "period": "daily",
        "sort_order": 1,
        "is_active": True,
    },
    {
        "code": "daily_play_3",
        "title": "Play 3 games",
        "description": "Complete three game sessions today.",
        "event_type": "PLAY_GAME",
        "target_value": 3,
        "reward_coins": 150,
        "reward_xp": 50,
        "period": "daily",
        "sort_order": 2,
        "is_active": True,
    },
    {
        "code": "daily_score_100",
        "title": "Score 100 points",
        "description": "Earn 100 points across game sessions.",
        "event_type": "SCORE_POINTS",
        "target_value": 100,
        "reward_coins": 80,
        "reward_xp": 30,
        "period": "daily",
        "sort_order": 3,
        "is_active": True,
    },
    {
        "code": "daily_open_pack",
        "title": "Open 1 pack",
        "description": "Open any pack today.",
        "event_type": "OPEN_PACK",
        "target_value": 1,
        "reward_coins": 60,
        "reward_xp": 20,
        "period": "daily",
        "sort_order": 4,
        "is_active": True,
    },
    {
        "code": "weekly_play_10",
        "title": "Play 10 games",
        "description": "Complete ten game sessions this week.",
        "event_type": "PLAY_GAME",
        "target_value": 10,
        "reward_coins": 500,
        "reward_xp": 200,
        "period": "weekly",
        "sort_order": 1,
        "is_active": True,
    },
    {
        "code": "weekly_win_3",
        "title": "Win 3 PvP matches",
        "description": "Win three PvP matches this week.",
        "event_type": "WIN_GAME",
        "target_value": 3,
        "reward_coins": 600,
        "reward_xp": 250,
        "period": "weekly",
        "sort_order": 2,
        "is_active": True,
    },
    {
        "code": "weekly_score_1000",
        "title": "Score 1000 points",
        "description": "Earn 1000 points this week.",
        "event_type": "SCORE_POINTS",
        "target_value": 1000,
        "reward_coins": 800,
        "reward_xp": 300,
        "period": "weekly",
        "sort_order": 3,
        "is_active": True,
    },
]


async def seed_demo_quests(db: AsyncSession) -> None:
    for spec in DEMO_QUESTS:
        code = str(spec["code"])
        quest = await db.scalar(select(Quest).where(Quest.code == code))
        if quest is None:
            quest = Quest(**spec)
            db.add(quest)
            await db.flush()
        else:
            for field, value in spec.items():
                setattr(quest, field, value)
    await db.commit()


async def _main() -> None:
    async with SessionFactory() as db:
        await seed_demo_quests(db)
    print("Demo quests seeded")


if __name__ == "__main__":
    asyncio.run(_main())
