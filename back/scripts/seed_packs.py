import asyncio
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers all ORM mappers)
from app.core.database import SessionFactory
from app.modules.packs.models import Pack, PackRarityProbability

DEMO_PACKS: list[dict[str, Any]] = [
    {
        "code": "starter",
        "name": "Bronze Pack",
        "description": "Five cards with a guaranteed rare player.",
        "price": 250,
        "cards_count": 5,
        "category": "bronze",
        "min_rarity": "rare",
        "purchase_limit_per_user": 10,
        "purchase_limit_period": "daily",
        "walkout_min_rarity": "icon",
        "walkout_min_overall": 90,
        "probabilities": [
            ("rare", "92.00", True),
            ("special", "8.00", False),
        ],
    },
    {
        "code": "silver",
        "name": "Silver Pack",
        "description": "Five cards with a guaranteed rare and a chance at special.",
        "price": 400,
        "cards_count": 5,
        "category": "silver",
        "min_rarity": "rare",
        "purchase_limit_per_user": 10,
        "purchase_limit_period": "daily",
        "walkout_min_rarity": "icon",
        "walkout_min_overall": 90,
        "probabilities": [
            ("rare", "80.00", True),
            ("special", "18.00", False),
            ("world_class", "2.00", False),
        ],
    },
    {
        "code": "gold",
        "name": "Gold Pack",
        "description": "Five cards with a guaranteed special.",
        "price": 750,
        "cards_count": 5,
        "category": "gold",
        "min_rarity": "rare",
        "purchase_limit_per_user": 5,
        "purchase_limit_period": "daily",
        "walkout_min_rarity": "icon",
        "walkout_min_overall": 90,
        "probabilities": [
            ("rare", "55.00", False),
            ("special", "32.00", True),
            ("world_class", "11.00", False),
            ("icon", "2.00", False),
        ],
    },
    {
        "code": "rare_gold",
        "name": "Rare Gold Pack",
        "description": "Five cards with a guaranteed world class player.",
        "price": 1200,
        "cards_count": 5,
        "category": "rare_gold",
        "min_rarity": "rare",
        "purchase_limit_per_user": 5,
        "purchase_limit_period": "daily",
        "walkout_min_rarity": "icon",
        "walkout_min_overall": 90,
        "probabilities": [
            ("rare", "40.00", False),
            ("special", "35.00", False),
            ("world_class", "20.00", True),
            ("icon", "5.00", False),
        ],
    },
    {
        "code": "epic",
        "name": "Epic Pack",
        "description": "Five cards with a guaranteed world class and Epic chance.",
        "price": 1800,
        "cards_count": 5,
        "category": "epic",
        "min_rarity": "special",
        "purchase_limit_per_user": 3,
        "purchase_limit_period": "daily",
        "walkout_min_rarity": "icon",
        "walkout_min_overall": 90,
        "probabilities": [
            ("special", "55.00", False),
            ("world_class", "33.00", True),
            ("icon", "10.00", False),
            ("legend", "2.00", False),
        ],
    },
    {
        "code": "special",
        "name": "Special Pack",
        "description": "Three event cards with a guaranteed special pull.",
        "price": 1500,
        "cards_count": 3,
        "category": "special",
        "min_rarity": "special",
        "purchase_limit_per_user": 3,
        "purchase_limit_period": "daily",
        "walkout_min_rarity": "icon",
        "walkout_min_overall": 90,
        "probabilities": [
            ("special", "65.00", True),
            ("world_class", "25.00", False),
            ("icon", "8.00", False),
            ("legend", "2.00", False),
        ],
    },
    {
        "code": "legend",
        "name": "Legendary Pack",
        "description": "Five cards with a guaranteed Icon and Legendary chance.",
        "price": 2500,
        "cards_count": 5,
        "category": "legendary",
        "min_rarity": "world_class",
        "purchase_limit_per_user": 2,
        "purchase_limit_period": "daily",
        "walkout_min_rarity": "icon",
        "walkout_min_overall": 90,
        "probabilities": [
            ("special", "35.00", False),
            ("world_class", "40.00", False),
            ("icon", "20.00", True),
            ("legend", "5.00", False),
        ],
    },
    {
        "code": "icon",
        "name": "Icon Pack",
        "description": "Three cards with a guaranteed Icon or Legendary player.",
        "price": 5000,
        "cards_count": 3,
        "category": "icon",
        "min_rarity": "icon",
        "purchase_limit_per_user": 1,
        "purchase_limit_period": "daily",
        "walkout_min_rarity": "icon",
        "walkout_min_overall": 90,
        "probabilities": [
            ("icon", "82.00", True),
            ("legend", "18.00", False),
        ],
    },
]


async def seed_demo_packs(db: AsyncSession) -> None:
    for spec in DEMO_PACKS:
        data = dict(spec)
        probabilities_spec = data.pop("probabilities")
        code = str(data["code"])

        pack = await db.scalar(select(Pack).where(Pack.code == code))
        if pack is None:
            pack = Pack(**data)
            db.add(pack)
            await db.flush()
        else:
            for field, value in data.items():
                setattr(pack, field, value)

        existing_rows = (
            (
                await db.execute(
                    select(PackRarityProbability).where(
                        PackRarityProbability.pack_id == pack.id
                    )
                )
            )
            .scalars()
            .all()
        )
        existing_by_rarity = {row.rarity: row for row in existing_rows}
        wanted: set[str] = set()

        for rarity_value, probability_value, guaranteed_value in probabilities_spec:
            rarity = str(rarity_value)
            probability = Decimal(str(probability_value))
            guaranteed = bool(guaranteed_value)
            wanted.add(rarity)

            row = existing_by_rarity.get(rarity)
            if row is None:
                db.add(
                    PackRarityProbability(
                        pack_id=pack.id,
                        rarity=rarity,
                        probability=probability,
                        guaranteed=guaranteed,
                    )
                )
            else:
                row.probability = probability
                row.guaranteed = guaranteed

        for rarity, row in existing_by_rarity.items():
            if rarity not in wanted:
                await db.delete(row)

    await db.commit()


async def _main() -> None:
    async with SessionFactory() as db:
        await seed_demo_packs(db)
    print("Demo packs seeded")


if __name__ == "__main__":
    asyncio.run(_main())
