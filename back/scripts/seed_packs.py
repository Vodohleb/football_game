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
        "name": "Starter Pack",
        "description": "Three cards with a guaranteed rare.",
        "price": 250,
        "cards_count": 3,
        "probabilities": [
            ("common", "69.00", False),
            ("rare", "26.00", True),
            ("special", "5.00", False),
        ],
    },
    {
        "code": "gold",
        "name": "Gold Pack",
        "description": "Five cards with a guaranteed special.",
        "price": 750,
        "cards_count": 5,
        "probabilities": [
            ("rare", "50.00", False),
            ("special", "35.00", True),
            ("world_class", "15.00", False),
        ],
    },
    {
        "code": "legend",
        "name": "Legend Pack",
        "description": "Five cards with a guaranteed world class.",
        "price": 2000,
        "cards_count": 5,
        "probabilities": [
            ("special", "40.00", False),
            ("world_class", "35.00", True),
            ("icon", "20.00", False),
            ("legend", "5.00", False),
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
