import asyncio
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import SessionFactory
from app.modules.cards.models import PlayerCard
from app.modules.players.models import PlayerCareerEntry, PlayerCatalog, PlayerFact

DEMO_SEASON = "2025/26"
DEMO_SOURCE = "demo-seed"
DEMO_VERIFIED = date(2025, 8, 1)

DEMO_PLAYERS: list[dict[str, Any]] = [
    {
        "external_id": "demo-001",
        "full_name": "Lucas Vega",
        "short_name": "L. Vega",
        "nationality": "Argentina",
        "birth_date": date(1996, 4, 12),
        "primary_position": "ST",
        "secondary_positions": ["CF", "LW"],
        "current_club": "Atletico Norte",
        "league": "Liga Demo",
        "photo_url": None,
        "is_active": True,
    },
    {
        "external_id": "demo-002",
        "full_name": "Diego Marino",
        "short_name": "D. Marino",
        "nationality": "Spain",
        "birth_date": date(1994, 9, 3),
        "primary_position": "CM",
        "secondary_positions": ["CAM"],
        "current_club": "Real Costa",
        "league": "Liga Demo",
        "photo_url": None,
        "is_active": True,
    },
    {
        "external_id": "demo-003",
        "full_name": "Karim Osman",
        "short_name": "K. Osman",
        "nationality": "Egypt",
        "birth_date": date(1998, 1, 21),
        "primary_position": "CB",
        "secondary_positions": ["CDM"],
        "current_club": "FC Delta",
        "league": "Liga Demo",
        "photo_url": None,
        "is_active": True,
    },
    {
        "external_id": "demo-004",
        "full_name": "Noah Fischer",
        "short_name": "N. Fischer",
        "nationality": "Germany",
        "birth_date": date(1993, 11, 8),
        "primary_position": "GK",
        "secondary_positions": [],
        "current_club": "Rhein Stadt",
        "league": "Bundes Demo",
        "photo_url": None,
        "is_active": True,
    },
    {
        "external_id": "demo-005",
        "full_name": "Mateo Silva",
        "short_name": "M. Silva",
        "nationality": "Brazil",
        "birth_date": date(2000, 6, 17),
        "primary_position": "LW",
        "secondary_positions": ["LM", "ST"],
        "current_club": "Santos Azul",
        "league": "Liga Demo",
        "photo_url": None,
        "is_active": True,
    },
    {
        "external_id": "demo-006",
        "full_name": "Kenji Sato",
        "short_name": "K. Sato",
        "nationality": "Japan",
        "birth_date": date(1997, 3, 30),
        "primary_position": "CAM",
        "secondary_positions": ["CM", "RW"],
        "current_club": "Tokyo Rise",
        "league": "J-League Demo",
        "photo_url": None,
        "is_active": True,
    },
    {
        "external_id": "demo-007",
        "full_name": "Omar Haddad",
        "short_name": "O. Haddad",
        "nationality": "Morocco",
        "birth_date": date(1999, 2, 14),
        "primary_position": "RB",
        "secondary_positions": ["RWB"],
        "current_club": "Atlas FC",
        "league": "Liga Demo",
        "photo_url": None,
        "is_active": True,
    },
    {
        "external_id": "demo-008",
        "full_name": "Luca Moretti",
        "short_name": "L. Moretti",
        "nationality": "Italy",
        "birth_date": date(1995, 5, 22),
        "primary_position": "CDM",
        "secondary_positions": ["CM"],
        "current_club": "Roma Nord",
        "league": "Serie Demo",
        "photo_url": None,
        "is_active": True,
    },
    {
        "external_id": "demo-009",
        "full_name": "Erik Novak",
        "short_name": "E. Novak",
        "nationality": "Czechia",
        "birth_date": date(2001, 8, 9),
        "primary_position": "LW",
        "secondary_positions": ["LM"],
        "current_club": "Praha United",
        "league": "Central Demo",
        "photo_url": None,
        "is_active": True,
    },
]

DEMO_CARDS: list[dict[str, Any]] = [
    {
        "external_id": "demo-001",
        "card_name": "Lucas Vega Base",
        "rarity": "common",
        "overall_rating": 74,
        "pace": 82,
        "shooting": 76,
        "passing": 62,
        "dribbling": 74,
        "defending": 38,
        "physical": 70,
        "card_design": "base",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-001",
        "card_name": "Lucas Vega Rare",
        "rarity": "rare",
        "overall_rating": 82,
        "pace": 88,
        "shooting": 84,
        "passing": 70,
        "dribbling": 82,
        "defending": 42,
        "physical": 78,
        "card_design": "rare",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-002",
        "card_name": "Diego Marino Rare",
        "rarity": "rare",
        "overall_rating": 80,
        "pace": 70,
        "shooting": 74,
        "passing": 83,
        "dribbling": 81,
        "defending": 65,
        "physical": 72,
        "card_design": "rare",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-002",
        "card_name": "Diego Marino Special",
        "rarity": "special",
        "overall_rating": 86,
        "pace": 78,
        "shooting": 82,
        "passing": 90,
        "dribbling": 88,
        "defending": 70,
        "physical": 76,
        "card_design": "special",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-003",
        "card_name": "Karim Osman Base",
        "rarity": "common",
        "overall_rating": 72,
        "pace": 62,
        "shooting": 40,
        "passing": 58,
        "dribbling": 55,
        "defending": 74,
        "physical": 80,
        "card_design": "base",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-003",
        "card_name": "Karim Osman Special",
        "rarity": "special",
        "overall_rating": 84,
        "pace": 70,
        "shooting": 48,
        "passing": 66,
        "dribbling": 62,
        "defending": 86,
        "physical": 88,
        "card_design": "special",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-004",
        "card_name": "Noah Fischer Base",
        "rarity": "common",
        "overall_rating": 71,
        "pace": 60,
        "shooting": 25,
        "passing": 55,
        "dribbling": 50,
        "defending": 20,
        "physical": 70,
        "card_design": "base",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-004",
        "card_name": "Noah Fischer World Class",
        "rarity": "world_class",
        "overall_rating": 89,
        "pace": 70,
        "shooting": 30,
        "passing": 72,
        "dribbling": 65,
        "defending": 25,
        "physical": 86,
        "card_design": "gold",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-005",
        "card_name": "Mateo Silva Rare",
        "rarity": "rare",
        "overall_rating": 81,
        "pace": 90,
        "shooting": 78,
        "passing": 74,
        "dribbling": 88,
        "defending": 40,
        "physical": 62,
        "card_design": "rare",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-005",
        "card_name": "Mateo Silva Icon",
        "rarity": "icon",
        "overall_rating": 91,
        "pace": 95,
        "shooting": 88,
        "passing": 84,
        "dribbling": 94,
        "defending": 45,
        "physical": 70,
        "card_design": "icon",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-006",
        "card_name": "Kenji Sato World Class",
        "rarity": "world_class",
        "overall_rating": 88,
        "pace": 82,
        "shooting": 86,
        "passing": 90,
        "dribbling": 91,
        "defending": 55,
        "physical": 68,
        "card_design": "gold",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-006",
        "card_name": "Kenji Sato Legend",
        "rarity": "legend",
        "overall_rating": 94,
        "pace": 88,
        "shooting": 92,
        "passing": 96,
        "dribbling": 97,
        "defending": 60,
        "physical": 74,
        "card_design": "legend",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-007",
        "card_name": "Omar Haddad Rare",
        "rarity": "rare",
        "overall_rating": 79,
        "pace": 86,
        "shooting": 60,
        "passing": 70,
        "dribbling": 74,
        "defending": 72,
        "physical": 76,
        "card_design": "rare",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-008",
        "card_name": "Luca Moretti Special",
        "rarity": "special",
        "overall_rating": 83,
        "pace": 68,
        "shooting": 70,
        "passing": 86,
        "dribbling": 80,
        "defending": 82,
        "physical": 78,
        "card_design": "special",
        "season": DEMO_SEASON,
    },
    {
        "external_id": "demo-009",
        "card_name": "Erik Novak World Class",
        "rarity": "world_class",
        "overall_rating": 87,
        "pace": 90,
        "shooting": 82,
        "passing": 80,
        "dribbling": 89,
        "defending": 44,
        "physical": 68,
        "card_design": "gold",
        "season": DEMO_SEASON,
    },
]

DEMO_CAREER: dict[str, list[dict[str, Any]]] = {
    "demo-001": [
        {
            "team_name": "Atletico Norte",
            "team_type": "club",
            "league": "Liga Demo",
            "start_date": date(2018, 7, 1),
            "end_date": date(2022, 6, 30),
            "appearances": 120,
            "goals": 58,
            "trophies": ["Demo Cup 2019", "Demo Cup 2021"],
        },
        {
            "team_name": "Real Costa",
            "team_type": "club",
            "league": "Liga Demo",
            "start_date": date(2022, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 64,
            "goals": 31,
            "trophies": ["Super Demo 2023"],
        },
        {
            "team_name": "Argentina",
            "team_type": "national",
            "league": None,
            "start_date": date(2021, 1, 1),
            "end_date": None,
            "appearances": 28,
            "goals": 12,
            "trophies": ["Copa Demo 2022"],
        },
    ],
    "demo-002": [
        {
            "team_name": "Real Costa",
            "team_type": "club",
            "league": "Liga Demo",
            "start_date": date(2015, 7, 1),
            "end_date": date(2023, 6, 30),
            "appearances": 210,
            "goals": 45,
            "trophies": ["Demo Cup 2018", "Demo Cup 2020"],
        },
        {
            "team_name": "FC Delta",
            "team_type": "club",
            "league": "Liga Demo",
            "start_date": date(2023, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 30,
            "goals": 6,
            "trophies": [],
        },
        {
            "team_name": "Spain",
            "team_type": "national",
            "league": None,
            "start_date": date(2019, 1, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 40,
            "goals": 5,
            "trophies": ["Demo Nations Cup 2021"],
        },
    ],
    "demo-003": [
        {
            "team_name": "FC Delta",
            "team_type": "club",
            "league": "Liga Demo",
            "start_date": date(2019, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 130,
            "goals": 8,
            "trophies": ["Demo Shield 2022"],
        },
        {
            "team_name": "Egypt",
            "team_type": "national",
            "league": None,
            "start_date": date(2020, 1, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 35,
            "goals": 2,
            "trophies": [],
        },
    ],
    "demo-004": [
        {
            "team_name": "Rhein Stadt",
            "team_type": "club",
            "league": "Bundes Demo",
            "start_date": date(2016, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 240,
            "goals": 0,
            "trophies": ["Bundes Demo 2019", "Bundes Demo 2022"],
        },
        {
            "team_name": "Germany",
            "team_type": "national",
            "league": None,
            "start_date": date(2018, 1, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 50,
            "goals": 0,
            "trophies": [],
        },
    ],
    "demo-005": [
        {
            "team_name": "Santos Azul",
            "team_type": "club",
            "league": "Liga Demo",
            "start_date": date(2019, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 150,
            "goals": 60,
            "trophies": ["Liga Demo 2023"],
        },
        {
            "team_name": "Brazil",
            "team_type": "national",
            "league": None,
            "start_date": date(2021, 1, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 25,
            "goals": 9,
            "trophies": [],
        },
    ],
    "demo-006": [
        {
            "team_name": "Tokyo Rise",
            "team_type": "club",
            "league": "J-League Demo",
            "start_date": date(2018, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 190,
            "goals": 70,
            "trophies": ["J-League Demo 2021", "J-League Demo 2023"],
        },
        {
            "team_name": "Japan",
            "team_type": "national",
            "league": None,
            "start_date": date(2019, 1, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 45,
            "goals": 18,
            "trophies": [],
        },
    ],
    "demo-007": [
        {
            "team_name": "Atlas FC",
            "team_type": "club",
            "league": "Liga Demo",
            "start_date": date(2020, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 110,
            "goals": 6,
            "trophies": ["Demo Shield 2023"],
        },
    ],
    "demo-008": [
        {
            "team_name": "Roma Nord",
            "team_type": "club",
            "league": "Serie Demo",
            "start_date": date(2017, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 180,
            "goals": 20,
            "trophies": ["Serie Demo 2021"],
        },
    ],
    "demo-009": [
        {
            "team_name": "Praha United",
            "team_type": "club",
            "league": "Central Demo",
            "start_date": date(2019, 7, 1),
            "end_date": date(2024, 6, 30),
            "appearances": 140,
            "goals": 45,
            "trophies": ["Central Demo 2022"],
        },
    ],
}

DEMO_FACTS: dict[str, list[str]] = {
    "demo-001": [
        "Scored a hat-trick in the 2021 Demo Cup final.",
        "Finished as the Liga Demo top scorer in 2021.",
    ],
    "demo-002": [
        "Recorded 20 assists in a single Liga Demo season.",
    ],
    "demo-003": [
        "Captained FC Delta for three seasons.",
    ],
    "demo-004": [
        "Saved a penalty in the 2022 Bundes Demo final.",
    ],
    "demo-005": [
        "Won the Liga Demo Young Player award in 2021.",
    ],
    "demo-006": [
        "Top scorer of the J-League Demo in 2023.",
    ],
    "demo-007": [
        "Won the Demo Shield with Atlas FC.",
    ],
    "demo-008": [
        "Completed over 180 appearances for Roma Nord.",
    ],
    "demo-009": [
        "Named Central Demo Player of the Year in 2022.",
    ],
}


_DEMO_POSITION_PROFILES: list[tuple[str, list[str]]] = [
    ("GK", []),
    ("LB", ["LWB"]),
    ("CB", ["CDM"]),
    ("CB", []),
    ("RB", ["RWB"]),
    ("CDM", ["CM"]),
    ("CM", ["CAM"]),
    ("CAM", ["CM"]),
    ("LW", ["LM"]),
    ("ST", ["CF"]),
    ("RW", ["RM"]),
]

_DEMO_STAT_PROFILES: dict[str, tuple[int, int, int, int, int, int]] = {
    "GK": (55, 25, 60, 50, 25, 82),
    "LB": (82, 48, 70, 72, 74, 72),
    "CB": (63, 40, 62, 55, 84, 86),
    "RB": (82, 50, 70, 72, 74, 72),
    "CDM": (68, 60, 74, 70, 82, 82),
    "CM": (72, 70, 82, 80, 72, 74),
    "CAM": (78, 80, 84, 88, 50, 66),
    "LW": (91, 82, 76, 89, 40, 62),
    "ST": (86, 92, 68, 82, 38, 78),
    "RW": (90, 84, 76, 88, 40, 62),
}

_DEMO_FIRST_NAMES = [
    "Adrian",
    "Bruno",
    "Carlos",
    "Dmitri",
    "Elias",
    "Felix",
    "Gabriel",
    "Hugo",
]
_DEMO_LAST_NAMES = [
    "Almeida",
    "Bakker",
    "Costa",
    "Duarte",
    "Eriksen",
    "Ferreira",
    "Garcia",
    "Hansen",
    "Ilic",
    "Jensen",
    "Kovac",
    "Larsen",
    "Mendes",
    "Novak",
    "Olsen",
    "Pereira",
    "Rossi",
    "Santos",
    "Tavares",
    "Vidal",
]
_DEMO_NATIONALITIES = [
    "Portugal",
    "Netherlands",
    "Brazil",
    "Argentina",
    "Denmark",
    "Spain",
    "France",
    "Croatia",
    "Serbia",
    "Sweden",
    "Uruguay",
    "Italy",
]
_DEMO_CLUBS = [
    "Porto Demo",
    "Amsterdam FC",
    "Rio Athletic",
    "Buenos United",
    "Copenhagen XI",
    "Madrid Sur",
    "Lyon Demo",
    "Zagreb FC",
    "Belgrade United",
    "Stockholm IF",
    "Montevideo FC",
    "Milano Nord",
]
_DEMO_LEAGUES = [
    "Liga Demo",
    "Bundes Demo",
    "Serie Demo",
    "Ligue Demo",
    "Eredivisie Demo",
    "Premier Demo",
]
_DEMO_SECOND_RARITIES = ["rare", "special", "world_class"]
_DEMO_CARD_DESIGNS = {
    "rare": "rare",
    "special": "special",
    "world_class": "gold",
}
_DEMO_RARITY_LABELS = {
    "rare": "Rare",
    "special": "Special",
    "world_class": "World Class",
}


def _demo_stats(position: str, overall: int) -> tuple[int, ...]:
    delta = overall - 75
    return tuple(
        max(20, min(99, value + delta))
        for value in _DEMO_STAT_PROFILES[position]
    )


for _offset in range(31):
    _external_id = f"demo-{_offset + 10:03d}"
    _position, _secondary = _DEMO_POSITION_PROFILES[
        _offset % len(_DEMO_POSITION_PROFILES)
    ]
    _full_name = (
        f"{_DEMO_FIRST_NAMES[_offset % len(_DEMO_FIRST_NAMES)]} "
        f"{_DEMO_LAST_NAMES[(_offset * 3) % len(_DEMO_LAST_NAMES)]}"
    )
    _nationality = _DEMO_NATIONALITIES[
        _offset % len(_DEMO_NATIONALITIES)
    ]
    _club = _DEMO_CLUBS[_offset % len(_DEMO_CLUBS)]
    _league = _DEMO_LEAGUES[_offset % len(_DEMO_LEAGUES)]
    DEMO_PLAYERS.append(
        {
            "external_id": _external_id,
            "full_name": _full_name,
            "short_name": (
                f"{_full_name.split()[0][0]}. {_full_name.split()[1]}"
            ),
            "nationality": _nationality,
            "birth_date": date(
                1990 + (_offset % 12),
                1 + (_offset % 12),
                1 + (_offset % 27),
            ),
            "primary_position": _position,
            "secondary_positions": _secondary,
            "current_club": _club,
            "league": _league,
            "photo_url": None,
            "is_active": True,
        }
    )

    _base_overall = 68 + (_offset % 11)
    _base_stats = _demo_stats(_position, _base_overall)
    DEMO_CARDS.append(
        {
            "external_id": _external_id,
            "card_name": f"{_full_name} Base",
            "rarity": "common",
            "overall_rating": _base_overall,
            "pace": _base_stats[0],
            "shooting": _base_stats[1],
            "passing": _base_stats[2],
            "dribbling": _base_stats[3],
            "defending": _base_stats[4],
            "physical": _base_stats[5],
            "card_design": "base",
            "season": DEMO_SEASON,
        }
    )

    _second_overall = min(94, _base_overall + 10)
    _second_stats = _demo_stats(_position, _second_overall)
    _second_rarity = _DEMO_SECOND_RARITIES[
        _offset % len(_DEMO_SECOND_RARITIES)
    ]
    DEMO_CARDS.append(
        {
            "external_id": _external_id,
            "card_name": (
                f"{_full_name} {_DEMO_RARITY_LABELS[_second_rarity]}"
            ),
            "rarity": _second_rarity,
            "overall_rating": _second_overall,
            "pace": _second_stats[0],
            "shooting": _second_stats[1],
            "passing": _second_stats[2],
            "dribbling": _second_stats[3],
            "defending": _second_stats[4],
            "physical": _second_stats[5],
            "card_design": _DEMO_CARD_DESIGNS[_second_rarity],
            "season": DEMO_SEASON,
        }
    )

    DEMO_CAREER[_external_id] = [
        {
            "team_name": _club,
            "team_type": "club",
            "league": _league,
            "start_date": date(2019, 7, 1),
            "end_date": None,
            "appearances": 40 + _offset,
            "goals": 5 + (_offset % 20),
            "trophies": [],
        }
    ]


async def seed_demo_data(db: AsyncSession) -> None:
    players: dict[str, PlayerCatalog] = {}

    for spec in DEMO_PLAYERS:
        external_id = spec["external_id"]
        player = await db.scalar(
            select(PlayerCatalog).where(PlayerCatalog.external_id == external_id)
        )
        if player is None:
            player = PlayerCatalog(**spec)
            db.add(player)
            await db.flush()
        else:
            for field, value in spec.items():
                setattr(player, field, value)
        players[external_id] = player

    for card_spec in DEMO_CARDS:
        data = dict(card_spec)
        external_id = str(data.pop("external_id"))
        player = players[external_id]
        existing_card = await db.scalar(
            select(PlayerCard).where(
                PlayerCard.player_id == player.id,
                PlayerCard.card_name == data["card_name"],
                PlayerCard.season == data["season"],
            )
        )
        if existing_card is None:
            db.add(PlayerCard(player_id=player.id, **data))
        else:
            for field, value in data.items():
                setattr(existing_card, field, value)

    for external_id, entries in DEMO_CAREER.items():
        player = players[external_id]
        for entry in entries:
            existing_entry = await db.scalar(
                select(PlayerCareerEntry).where(
                    PlayerCareerEntry.player_id == player.id,
                    PlayerCareerEntry.team_name == entry["team_name"],
                    PlayerCareerEntry.start_date == entry["start_date"],
                )
            )
            payload = {
                **entry,
                "source": DEMO_SOURCE,
                "verified_at": DEMO_VERIFIED,
                "is_active": True,
            }
            if existing_entry is None:
                db.add(PlayerCareerEntry(player_id=player.id, **payload))
            else:
                for field, value in payload.items():
                    setattr(existing_entry, field, value)

    for external_id, facts in DEMO_FACTS.items():
        player = players[external_id]
        for fact_text in facts:
            existing_fact = await db.scalar(
                select(PlayerFact).where(
                    PlayerFact.player_id == player.id,
                    PlayerFact.text == fact_text,
                )
            )
            payload = {
                "fact_type": "trivia",
                "text": fact_text,
                "source": DEMO_SOURCE,
                "source_url": None,
                "verified_at": DEMO_VERIFIED,
                "is_active": True,
            }
            if existing_fact is None:
                db.add(PlayerFact(player_id=player.id, **payload))
            else:
                for field, value in payload.items():
                    setattr(existing_fact, field, value)

    await db.commit()


async def _main() -> None:
    async with SessionFactory() as db:
        await seed_demo_data(db)
    print("Demo player data seeded")


if __name__ == "__main__":
    asyncio.run(_main())
