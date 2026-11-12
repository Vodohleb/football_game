import asyncio
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers all ORM mappers)
from app.core.database import SessionFactory
from app.modules.games.config import GameTypeConfig
from app.modules.games.models import GameType

DEMO_GAMES: list[dict[str, Any]] = [
    {
        "code": "draft",
        "name": "Draft",
        "description": "Draft players and build the strongest squad.",
        "is_active": True,
        "config": {
            "minigame": True,
            "time_limit_seconds": 180,
            "max_score": 1000,
            "daily_attempts": 20,
            "reward_coins": 10,
            "coins_per_point": 0.2,
            "max_coins": 150,
            "reward_xp": 20,
            "xp_per_point": 0.1,
            "max_xp": 100,
        },
    },
    {
        "code": "guess_player",
        "name": "Guess the Player",
        "description": "Identify the footballer from the full career timeline.",
        "is_active": True,
        "config": {
            "minigame": True,
            "time_limit_seconds": 180,
            "max_score": 10000,
            "daily_attempts": 20,
            "reward_coins": 5,
            "coins_per_point": 0.2,
            "max_coins": 100,
            "reward_xp": 15,
            "xp_per_point": 0.1,
            "max_xp": 80,
        },
    },
    {
        "code": "penalty",
        "name": "Penalty",
        "description": "Take five penalties and beat the keeper.",
        "is_active": True,
        "config": {
            "minigame": True,
            "time_limit_seconds": 120,
            "max_score": 1000,
            "daily_attempts": 20,
            "reward_coins": 10,
            "coins_per_point": 0.2,
            "max_coins": 150,
            "reward_xp": 20,
            "xp_per_point": 0.1,
            "max_xp": 100,
        },
    },
    {
        "code": "tiki_taka_toe",
        "name": "Tiki-Taka-Toe",
        "description": "Fill a 3x3 grid with players matching conditions.",
        "is_active": True,
        "config": {
            "minigame": True,
            "time_limit_seconds": 300,
            "max_score": 300,
            "daily_attempts": 20,
            "reward_coins": 10,
            "coins_per_point": 0.3,
            "max_coins": 120,
            "reward_xp": 20,
            "xp_per_point": 0.15,
            "max_xp": 100,
        },
    },
    {
        "code": "higher_lower",
        "name": "Higher or Lower",
        "description": "Guess whether the next statistic is higher or lower.",
        "is_active": True,
        "config": {
            "minigame": True,
            "time_limit_seconds": 180,
            "max_score": 500,
            "daily_attempts": 20,
            "reward_coins": 10,
            "coins_per_point": 0.2,
            "max_coins": 150,
            "reward_xp": 20,
            "xp_per_point": 0.1,
            "max_xp": 100,
        },
    },
    {
        "code": "mystery_player",
        "name": "Mystery Player",
        "description": "Reveal four clues and identify the mystery player.",
        "is_active": True,
        "config": {
            "minigame": True,
            "time_limit_seconds": 240,
            "max_score": 10000,
            "daily_attempts": 20,
            "reward_coins": 10,
            "coins_per_point": 0.2,
            "max_coins": 150,
            "reward_xp": 20,
            "xp_per_point": 0.1,
            "max_xp": 100,
            "hint_rewards": {"1": 400, "2": 300, "3": 200, "4": 100},
        },
    },
    {
        "code": "pvp_penalty",
        "name": "PvP Penalty",
        "description": "Five-round penalty duel against another player.",
        "is_active": True,
        "config": {
            "pvp": True,
            "time_limit_seconds": 600,
            "max_score": 5,
        },
    },
    {
        "code": "pvp_quiz",
        "name": "PvP Football Quiz",
        "description": "Five-question football quiz duel.",
        "is_active": True,
        "config": {
            "pvp": True,
            "time_limit_seconds": 600,
            "max_score": 5,
        },
    },
]


async def seed_demo_games(db: AsyncSession) -> None:
    for spec in DEMO_GAMES:
        GameTypeConfig.model_validate(spec["config"])
        code = str(spec["code"])
        game_type = await db.scalar(
            select(GameType).where(GameType.code == code)
        )
        if game_type is None:
            game_type = GameType(**spec)
            db.add(game_type)
            await db.flush()
        else:
            for field, value in spec.items():
                setattr(game_type, field, value)

    await db.commit()


async def _main() -> None:
    async with SessionFactory() as db:
        await seed_demo_games(db)
    print("Demo game types seeded")


if __name__ == "__main__":
    asyncio.run(_main())
