# ruff: noqa: E501
"""Curated real-footballer seed.

This is the bootstrap dataset for the playable catalog. It contains real
players, clubs and leagues. Ratings are calculated by the project's own
versioned rating engine (no EA data is copied). Photos stay empty until a
licensed media asset is uploaded through the admin media library.

Source metadata is recorded on every row (`data_provider="curated"`).
Run:  python -m scripts.seed_real_players
"""

from __future__ import annotations

import asyncio
import hashlib
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import SessionFactory
from app.modules.cards.models import PlayerCard
from app.modules.players.models import (
    PlayerAttribute,
    PlayerCareerEntry,
    PlayerCatalog,
)
from app.modules.players.rating_engine import (
    FORMULA_VERSION,
    attributes_from_overall,
    rarity_for,
)

SEASON = "2025/26"
PROVIDER = "curated"
SOURCE = "curated-football-catalog"


def _d(year: int, month: int, day: int) -> date:
    return date(year, month, day)


# key, full name, nationality, position, club, league, OVR, birth,
# height_cm, preferred_foot, secondary positions
CURATED_PLAYERS: list[tuple[str, str, str, str, str, str, int, date, int, str, list[str]]] = [
    ("kylian-mbappe", "Kylian Mbappe", "France", "ST", "Real Madrid", "La Liga", 91, _d(1998, 12, 20), 178, "right", ["CF", "LW"]),
    ("erling-haaland", "Erling Haaland", "Norway", "ST", "Manchester City", "Premier League", 91, _d(2000, 7, 21), 195, "left", ["CF"]),
    ("vinicius-junior", "Vinicius Junior", "Brazil", "LW", "Real Madrid", "La Liga", 90, _d(2000, 7, 12), 176, "right", ["LM", "CF"]),
    ("harry-kane", "Harry Kane", "England", "ST", "Bayern Munich", "Bundesliga", 90, _d(1993, 7, 28), 188, "right", ["CF"]),
    ("mohamed-salah", "Mohamed Salah", "Egypt", "RW", "Liverpool", "Premier League", 89, _d(1992, 6, 15), 175, "left", ["RM", "ST"]),
    ("jude-bellingham", "Jude Bellingham", "England", "CAM", "Real Madrid", "La Liga", 90, _d(2003, 6, 29), 186, "right", ["CM", "CF"]),
    ("kevin-de-bruyne", "Kevin De Bruyne", "Belgium", "CM", "Napoli", "Serie A", 89, _d(1991, 6, 28), 181, "right", ["CAM", "CDM"]),
    ("rodri", "Rodri", "Spain", "CDM", "Manchester City", "Premier League", 89, _d(1996, 6, 22), 191, "right", ["CM", "CB"]),
    ("ruben-dias", "Ruben Dias", "Portugal", "CB", "Manchester City", "Premier League", 89, _d(1997, 5, 14), 187, "right", ["CDM"]),
    ("virgil-van-dijk", "Virgil van Dijk", "Netherlands", "CB", "Liverpool", "Premier League", 88, _d(1991, 7, 8), 193, "right", ["CDM"]),
    ("thibaut-courtois", "Thibaut Courtois", "Belgium", "GK", "Real Madrid", "La Liga", 89, _d(1992, 5, 11), 199, "left", []),
    ("alisson-becker", "Alisson Becker", "Brazil", "GK", "Liverpool", "Premier League", 88, _d(1992, 10, 2), 191, "right", []),
    ("ederson-moraes", "Ederson Moraes", "Brazil", "GK", "Manchester City", "Premier League", 88, _d(1993, 8, 17), 188, "left", []),
    ("marc-andre-ter-stegen", "Marc-Andre ter Stegen", "Germany", "GK", "Barcelona", "La Liga", 87, _d(1992, 4, 30), 187, "right", []),
    ("gianluigi-donnarumma", "Gianluigi Donnarumma", "Italy", "GK", "Manchester City", "Premier League", 86, _d(1999, 2, 25), 196, "right", []),
    ("jan-oblak", "Jan Oblak", "Slovenia", "GK", "Atletico Madrid", "La Liga", 86, _d(1993, 1, 7), 188, "right", []),
    ("emiliano-martinez", "Emiliano Martinez", "Argentina", "GK", "Aston Villa", "Premier League", 85, _d(1992, 9, 2), 195, "right", []),
    ("mike-maignan", "Mike Maignan", "France", "GK", "AC Milan", "Serie A", 85, _d(1995, 7, 3), 191, "right", []),
    ("david-raya", "David Raya", "Spain", "GK", "Arsenal", "Premier League", 83, _d(1995, 9, 15), 183, "right", []),
    ("william-saliba", "William Saliba", "France", "CB", "Arsenal", "Premier League", 87, _d(2001, 3, 24), 192, "right", ["CDM"]),
    ("marquinhos", "Marquinhos", "Brazil", "CB", "Paris Saint-Germain", "Ligue 1", 87, _d(1994, 5, 14), 183, "right", ["CDM"]),
    ("antonio-rudiger", "Antonio Rudiger", "Germany", "CB", "Real Madrid", "La Liga", 86, _d(1993, 3, 3), 190, "right", ["LB"]),
    ("alessandro-bastoni", "Alessandro Bastoni", "Italy", "CB", "Inter", "Serie A", 85, _d(1999, 4, 13), 190, "left", ["LB"]),
    ("gabriel-magalhaes", "Gabriel Magalhaes", "Brazil", "CB", "Arsenal", "Premier League", 85, _d(1997, 12, 19), 190, "left", []),
    ("josko-gvardiol", "Josko Gvardiol", "Croatia", "CB", "Manchester City", "Premier League", 84, _d(2002, 1, 23), 185, "left", ["LB"]),
    ("kim-min-jae", "Kim Min-jae", "South Korea", "CB", "Bayern Munich", "Bundesliga", 84, _d(1996, 11, 15), 190, "right", []),
    ("cristian-romero", "Cristian Romero", "Argentina", "CB", "Tottenham Hotspur", "Premier League", 84, _d(1998, 4, 27), 185, "right", []),
    ("lisandro-martinez", "Lisandro Martinez", "Argentina", "CB", "Manchester United", "Premier League", 83, _d(1998, 1, 18), 175, "left", ["CDM"]),
    ("trent-alexander-arnold", "Trent Alexander-Arnold", "England", "RB", "Real Madrid", "La Liga", 86, _d(1998, 10, 7), 180, "right", ["RM", "CM"]),
    ("achraf-hakimi", "Achraf Hakimi", "Morocco", "RB", "Paris Saint-Germain", "Ligue 1", 86, _d(1998, 11, 4), 181, "right", ["RWB", "RM"]),
    ("alphonso-davies", "Alphonso Davies", "Canada", "LB", "Bayern Munich", "Bundesliga", 85, _d(2000, 11, 2), 181, "left", ["LWB", "LM"]),
    ("theo-hernandez", "Theo Hernandez", "France", "LB", "Al Hilal", "Saudi Pro League", 85, _d(1997, 10, 6), 184, "left", ["LWB", "LM"]),
    ("jules-kounde", "Jules Kounde", "France", "RB", "Barcelona", "La Liga", 85, _d(1998, 11, 12), 178, "right", ["CB", "RM"]),
    ("kyle-walker", "Kyle Walker", "England", "RB", "Burnley", "Premier League", 84, _d(1990, 5, 28), 183, "right", ["RWB", "CB"]),
    ("andrew-robertson", "Andrew Robertson", "Scotland", "LB", "Liverpool", "Premier League", 84, _d(1994, 3, 11), 178, "left", ["LWB", "LM"]),
    ("dani-carvajal", "Dani Carvajal", "Spain", "RB", "Real Madrid", "La Liga", 84, _d(1992, 1, 11), 173, "right", ["RWB"]),
    ("florian-wirtz", "Florian Wirtz", "Germany", "CAM", "Liverpool", "Premier League", 88, _d(2003, 5, 3), 177, "right", ["CM", "CF"]),
    ("jamal-musiala", "Jamal Musiala", "Germany", "CAM", "Bayern Munich", "Bundesliga", 87, _d(2003, 2, 26), 184, "right", ["CM", "LW"]),
    ("bruno-fernandes", "Bruno Fernandes", "Portugal", "CAM", "Manchester United", "Premier League", 87, _d(1994, 9, 8), 179, "right", ["CM", "CF"]),
    ("martin-odegaard", "Martin Odegaard", "Norway", "CAM", "Arsenal", "Premier League", 87, _d(1998, 12, 17), 178, "left", ["CM"]),
    ("federico-valverde", "Federico Valverde", "Uruguay", "CM", "Real Madrid", "La Liga", 87, _d(1998, 7, 22), 182, "right", ["CDM", "RM"]),
    ("pedri", "Pedri", "Spain", "CM", "Barcelona", "La Liga", 86, _d(2002, 11, 25), 174, "right", ["CAM"]),
    ("declan-rice", "Declan Rice", "England", "CDM", "Arsenal", "Premier League", 86, _d(1999, 1, 14), 185, "right", ["CM", "CB"]),
    ("bernardo-silva", "Bernardo Silva", "Portugal", "CM", "Manchester City", "Premier League", 86, _d(1994, 8, 10), 173, "left", ["CAM", "RM"]),
    ("joshua-kimmich", "Joshua Kimmich", "Germany", "CDM", "Bayern Munich", "Bundesliga", 86, _d(1995, 2, 8), 177, "right", ["CM", "RB"]),
    ("nicolo-barella", "Nicolo Barella", "Italy", "CM", "Inter", "Serie A", 86, _d(1997, 2, 7), 172, "right", ["CAM", "CDM"]),
    ("luka-modric", "Luka Modric", "Croatia", "CM", "AC Milan", "Serie A", 86, _d(1985, 9, 9), 172, "right", ["CAM"]),
    ("frenkie-de-jong", "Frenkie de Jong", "Netherlands", "CM", "Barcelona", "La Liga", 85, _d(1997, 5, 12), 181, "right", ["CDM"]),
    ("hakan-calhanoglu", "Hakan Calhanoglu", "Turkey", "CDM", "Inter", "Serie A", 85, _d(1994, 2, 8), 178, "right", ["CM", "CAM"]),
    ("gavi", "Gavi", "Spain", "CM", "Barcelona", "La Liga", 84, _d(2004, 8, 5), 173, "right", ["CAM"]),
    ("eduardo-camavinga", "Eduardo Camavinga", "France", "CM", "Real Madrid", "La Liga", 84, _d(2002, 11, 10), 182, "left", ["CDM", "LB"]),
    ("aurelien-tchouameni", "Aurelien Tchouameni", "France", "CDM", "Real Madrid", "La Liga", 84, _d(2000, 1, 27), 187, "right", ["CM", "CB"]),
    ("alexis-mac-allister", "Alexis Mac Allister", "Argentina", "CM", "Liverpool", "Premier League", 84, _d(1998, 12, 24), 174, "right", ["CAM", "CDM"]),
    ("ilka-gundogan", "Ilkay Gundogan", "Germany", "CM", "Galatasaray", "Super Lig", 84, _d(1990, 10, 24), 180, "right", ["CAM", "CDM"]),
    ("enzo-fernandez", "Enzo Fernandez", "Argentina", "CM", "Chelsea", "Premier League", 83, _d(2001, 1, 17), 178, "right", ["CDM", "CAM"]),
    ("moises-caicedo", "Moises Caicedo", "Ecuador", "CDM", "Chelsea", "Premier League", 83, _d(2001, 11, 2), 178, "right", ["CM"]),
    ("ryan-gravenberch", "Ryan Gravenberch", "Netherlands", "CM", "Liverpool", "Premier League", 83, _d(2002, 5, 16), 190, "right", ["CDM"]),
    ("dominik-szoboszlai", "Dominik Szoboszlai", "Hungary", "CAM", "Liverpool", "Premier League", 83, _d(2000, 10, 25), 186, "right", ["CM", "RM"]),
    ("khvicha-kvaratskhelia", "Khvicha Kvaratskhelia", "Georgia", "LW", "Paris Saint-Germain", "Ligue 1", 87, _d(2001, 2, 12), 183, "right", ["LM", "CAM"]),
    ("bukayo-saka", "Bukayo Saka", "England", "RW", "Arsenal", "Premier League", 87, _d(2001, 9, 5), 178, "left", ["RM", "LW"]),
    ("phil-foden", "Phil Foden", "England", "LW", "Manchester City", "Premier League", 87, _d(2000, 5, 28), 171, "left", ["CAM", "RW"]),
    ("son-heung-min", "Son Heung-min", "South Korea", "LW", "Los Angeles FC", "MLS", 86, _d(1992, 7, 8), 183, "right", ["ST", "LM"]),
    ("cole-palmer", "Cole Palmer", "England", "CAM", "Chelsea", "Premier League", 86, _d(2002, 5, 6), 189, "left", ["RW", "CM"]),
    ("lamine-yamal", "Lamine Yamal", "Spain", "RW", "Barcelona", "La Liga", 86, _d(2007, 7, 13), 180, "left", ["RM", "CAM"]),
    ("ousmane-dembele", "Ousmane Dembele", "France", "RW", "Paris Saint-Germain", "Ligue 1", 86, _d(1997, 5, 15), 178, "both", ["LW", "ST"]),
    ("rodrygo", "Rodrygo", "Brazil", "RW", "Real Madrid", "La Liga", 86, _d(2001, 1, 9), 174, "right", ["LW", "ST"]),
    ("rafael-leao", "Rafael Leao", "Portugal", "LW", "AC Milan", "Serie A", 86, _d(1999, 6, 10), 188, "right", ["ST", "LM"]),
    ("antoine-griezmann", "Antoine Griezmann", "France", "CF", "Atletico Madrid", "La Liga", 87, _d(1991, 3, 21), 176, "left", ["ST", "CAM"]),
    ("lautaro-martinez", "Lautaro Martinez", "Argentina", "ST", "Inter", "Serie A", 88, _d(1997, 8, 22), 174, "right", ["CF"]),
    ("robert-lewandowski", "Robert Lewandowski", "Poland", "ST", "Barcelona", "La Liga", 88, _d(1988, 8, 21), 185, "right", ["CF"]),
    ("julian-alvarez", "Julian Alvarez", "Argentina", "ST", "Atletico Madrid", "La Liga", 86, _d(2000, 1, 31), 170, "right", ["CF"]),
    ("victor-osimhen", "Victor Osimhen", "Nigeria", "ST", "Galatasaray", "Super Lig", 87, _d(1998, 12, 29), 185, "right", ["CF"]),
    ("alexander-isak", "Alexander Isak", "Sweden", "ST", "Liverpool", "Premier League", 86, _d(1999, 9, 21), 192, "right", ["CF"]),
    ("dusan-vlahovic", "Dusan Vlahovic", "Serbia", "ST", "Juventus", "Serie A", 84, _d(2000, 1, 28), 190, "left", ["CF"]),
    ("marcus-rashford", "Marcus Rashford", "England", "LW", "Barcelona", "La Liga", 84, _d(1997, 10, 31), 180, "right", ["ST", "LM"]),
    ("gabriel-martinelli", "Gabriel Martinelli", "Brazil", "LW", "Arsenal", "Premier League", 83, _d(2001, 6, 18), 176, "right", ["LM", "ST"]),
    ("darwin-nunez", "Darwin Nunez", "Uruguay", "ST", "Al Hilal", "Saudi Pro League", 83, _d(1999, 6, 24), 187, "right", ["CF"]),
    ("oscar-gloukh", "Oscar Gloukh", "Israel", "CAM", "Ajax", "Eredivisie", 78, _d(2004, 4, 1), 170, "right", ["CM"]),
    ("warren-zaire-emery", "Warren Zaire-Emery", "France", "CM", "Paris Saint-Germain", "Ligue 1", 82, _d(2006, 3, 8), 178, "right", ["CDM", "CAM"]),
    ("pau-cubarsi", "Pau Cubarsi", "Spain", "CB", "Barcelona", "La Liga", 81, _d(2007, 1, 22), 184, "right", []),
    ("kenan-yildiz", "Kenan Yildiz", "Turkey", "CAM", "Juventus", "Serie A", 81, _d(2005, 5, 4), 186, "left", ["LW", "CF"]),
    ("franco-mastantuono", "Franco Mastantuono", "Argentina", "RW", "Real Madrid", "La Liga", 80, _d(2007, 8, 14), 178, "left", ["CAM", "RM"]),
]


def _seed_for(key: str) -> int:
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)


async def seed_real_players(db: AsyncSession) -> int:
    for (
        key,
        full_name,
        nationality,
        position,
        club,
        league,
        overall,
        birth_date,
        height_cm,
        foot,
        secondary,
    ) in CURATED_PLAYERS:
        external_id = f"real:{key}"
        player = await db.scalar(
            select(PlayerCatalog).where(PlayerCatalog.external_id == external_id)
        )
        if player is None:
            player = PlayerCatalog(
                external_id=external_id,
                full_name=full_name,
                short_name=_short_name(full_name),
                nationality=nationality,
                birth_date=birth_date,
                primary_position=position,
                secondary_positions=secondary,
                current_club=club,
                league=league,
                height_cm=height_cm,
                preferred_foot=foot,
                gender="male",
                data_provider=PROVIDER,
                data_status="ACTIVE",
                external_ids={PROVIDER: key},
                last_synced_at=datetime.now(UTC),
                is_active=True,
            )
            db.add(player)
            await db.flush()
        else:
            player.full_name = full_name
            player.short_name = _short_name(full_name)
            player.nationality = nationality
            player.birth_date = birth_date
            player.primary_position = position
            player.secondary_positions = secondary
            player.current_club = club
            player.league = league
            player.height_cm = height_cm
            player.preferred_foot = foot
            player.data_provider = PROVIDER
            player.data_status = "ACTIVE"
            player.external_ids = {PROVIDER: key}
            player.last_synced_at = datetime.now(UTC)
            player.is_active = True

        stats = attributes_from_overall(
            position, overall, variation_seed=_seed_for(key)
        )
        await _upsert_attributes(db, player, stats)
        await _upsert_card(db, player, "Base", stats, card_design="base")
        if overall >= 85:
            boosted = attributes_from_overall(
                position, min(99, overall + 3), variation_seed=_seed_for(key) + 7
            )
            await _upsert_card(
                db,
                player,
                "Special",
                boosted,
                card_design="special",
            )
        await _upsert_career(db, player, club, league)

    await db.commit()
    return len(CURATED_PLAYERS)


def _short_name(full_name: str) -> str:
    parts = [part for part in full_name.split() if part]
    if len(parts) < 2:
        return full_name
    return f"{parts[0][0]}. {' '.join(parts[1:])}"


async def _upsert_attributes(
    db: AsyncSession, player: PlayerCatalog, stats: dict[str, int]
) -> None:
    existing = await db.scalar(
        select(PlayerAttribute).where(
            PlayerAttribute.player_id == player.id,
            PlayerAttribute.attribute_version == 1,
        )
    )
    payload: dict[str, Any] = {
        "overall_rating": stats["overall_rating"],
        "pace": stats["pace"],
        "shooting": stats["shooting"],
        "passing": stats["passing"],
        "dribbling": stats["dribbling"],
        "defending": stats["defending"],
        "physical": stats["physical"],
        "goalkeeper_diving": stats.get("goalkeeper_diving"),
        "goalkeeper_handling": stats.get("goalkeeper_handling"),
        "goalkeeper_kicking": stats.get("goalkeeper_kicking"),
        "goalkeeper_reflexes": stats.get("goalkeeper_reflexes"),
        "goalkeeper_speed": stats.get("goalkeeper_speed"),
        "goalkeeper_positioning": stats.get("goalkeeper_positioning"),
        "calculation_source": FORMULA_VERSION,
    }
    if existing is None:
        db.add(
            PlayerAttribute(
                player_id=player.id, attribute_version=1, **payload
            )
        )
    else:
        for field, value in payload.items():
            setattr(existing, field, value)
    player.attribute_version = 1


async def _upsert_card(
    db: AsyncSession,
    player: PlayerCatalog,
    suffix: str,
    stats: dict[str, int],
    *,
    card_design: str,
) -> None:
    card_name = f"{player.full_name} {suffix}"
    card = await db.scalar(
        select(PlayerCard).where(
            PlayerCard.player_id == player.id,
            PlayerCard.card_name == card_name,
            PlayerCard.season == SEASON,
        )
    )
    rarity = rarity_for(stats["overall_rating"])
    payload: dict[str, Any] = {
        "position": player.primary_position,
        "rarity": rarity,
        "overall_rating": stats["overall_rating"],
        "pace": stats["pace"],
        "shooting": stats["shooting"],
        "passing": stats["passing"],
        "dribbling": stats["dribbling"],
        "defending": stats["defending"],
        "physical": stats["physical"],
        "card_design": card_design,
        "season": SEASON,
        "is_active": True,
    }
    if card is None:
        db.add(
            PlayerCard(
                player_id=player.id, card_name=card_name, **payload
            )
        )
    else:
        for field, value in payload.items():
            setattr(card, field, value)


async def _upsert_career(
    db: AsyncSession, player: PlayerCatalog, club: str, league: str
) -> None:
    existing = await db.scalar(
        select(PlayerCareerEntry).where(
            PlayerCareerEntry.player_id == player.id,
            PlayerCareerEntry.team_name == club,
            PlayerCareerEntry.start_date.is_(None),
        )
    )
    if existing is not None:
        existing.league = league
        existing.is_active = True
        return
    db.add(
        PlayerCareerEntry(
            player_id=player.id,
            team_name=club,
            team_type="club",
            league=league,
            start_date=None,
            end_date=None,
            appearances=None,
            goals=None,
            trophies=[],
            source=SOURCE,
            verified_at=None,
            is_active=True,
        )
    )


async def _main() -> None:
    async with SessionFactory() as db:
        count = await seed_real_players(db)
    print(f"Seeded {count} curated real players")


if __name__ == "__main__":
    asyncio.run(_main())
