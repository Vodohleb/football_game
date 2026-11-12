"""Curated, OVR-gated player pool for the knowledge mini-games.

The pool is intentionally small: only recognisable players from the EA FC 27
catalog are eligible.  A player must be present in the local card catalog and
have an overall rating of at least 80.  Career data is required for Guess the
Player and is loaded from the local ``player_career_entries`` table.
"""

from __future__ import annotations

import secrets
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.modules.cards.models import PlayerCard
from app.modules.games.minigames.common import (
    daily_rng,
    normalize_text,
)
from app.modules.games.models import GameSession, GameType
from app.modules.players.models import PlayerCareerEntry, PlayerCatalog

MIN_OVERALL = 80

# Curated allow-list of well-known players.  The values are the stable EA
# external ids used by ``player_catalog.external_id``.  Players that are no
# longer in the local catalog simply do not enter the pool.
POPULAR_EXTERNAL_IDS: tuple[str, ...] = (
    "ea:231747",  # Kylian Mbappé
    "ea:239085",  # Erling Haaland
    "ea:202126",  # Harry Kane
    "ea:209331",  # Mohamed Salah
    "ea:252371",  # Jude Bellingham
    "ea:192985",  # Kevin De Bruyne
    "ea:231866",  # Rodri
    "ea:239818",  # Rúben Dias
    "ea:203376",  # Virgil van Dijk
    "ea:192119",  # Thibaut Courtois
    "ea:212831",  # Alisson
    "ea:210257",  # Ederson
    "ea:192448",  # Marc-André ter Stegen
    "ea:230621",  # Gianluigi Donnarumma
    "ea:200389",  # Jan Oblak
    "ea:202811",  # Emiliano Martínez
    "ea:215698",  # Mike Maignan
    "ea:220901",  # David Raya
    "ea:243715",  # William Saliba
    "ea:207865",  # Marquinhos
    "ea:205452",  # Antonio Rüdiger
    "ea:237383",  # Alessandro Bastoni
    "ea:251517",  # Joško Gvardiol
    "ea:237086",  # Kim Min Jae
    "ea:232488",  # Cristian Romero
    "ea:239301",  # Lisandro Martínez
    "ea:231281",  # Trent Alexander-Arnold
    "ea:235212",  # Achraf Hakimi
    "ea:234396",  # Alphonso Davies
    "ea:232656",  # Theo Hernández
    "ea:241486",  # Jules Koundé
    "ea:216267",  # Andrew Robertson
    "ea:256630",  # Florian Wirtz
    "ea:256790",  # Jamal Musiala
    "ea:212198",  # Bruno Fernandes
    "ea:222665",  # Martin Ødegaard
    "ea:239053",  # Federico Valverde
    "ea:251854",  # Pedri
    "ea:234378",  # Declan Rice
    "ea:218667",  # Bernardo Silva
    "ea:212622",  # Joshua Kimmich
    "ea:224232",  # Nicolò Barella
    "ea:177003",  # Luka Modrić
    "ea:228702",  # Frenkie de Jong
    "ea:208128",  # Hakan Çalhanoğlu
    "ea:264240",  # Gavi
    "ea:248243",  # Eduardo Camavinga
    "ea:241637",  # Aurélien Tchouaméni
    "ea:239837",  # Alexis Mac Allister
    "ea:247090",  # Enzo Fernández
    "ea:256079",  # Moisés Caicedo
    "ea:246104",  # Ryan Gravenberch
    "ea:236772",  # Dominik Szoboszlai
    "ea:247635",  # Khvicha Kvaratskhelia
    "ea:246669",  # Bukayo Saka
    "ea:237692",  # Phil Foden
    "ea:200104",  # Son Heung Min
    "ea:257534",  # Cole Palmer
    "ea:277643",  # Lamine Yamal
    "ea:231443",  # Ousmane Dembélé
    "ea:243812",  # Rodrygo
    "ea:241721",  # Rafael Leão
    "ea:194765",  # Antoine Griezmann
    "ea:231478",  # Lautaro Martínez
    "ea:188545",  # Robert Lewandowski
    "ea:246191",  # Julián Alvarez
    "ea:232293",  # Victor Osimhen
    "ea:233731",  # Alexander Isak
    "ea:246430",  # Dušan Vlahović
    "ea:231677",  # Marcus Rashford
    "ea:251566",  # Gabriel Martinelli
    "ea:270673",  # Warren Zaïre-Emery
    "ea:278046",  # Pau Cubarsí
    "ea:277954",  # Kenan Yıldız
    "ea:158023",  # Lionel Messi
    "ea:20801",  # Cristiano Ronaldo
)

POPULAR_NAMES: frozenset[str] = frozenset(
    normalize_text(name)
    for name in (
        "Kylian Mbappe",
        "Erling Haaland",
        "Harry Kane",
        "Mohamed Salah",
        "Jude Bellingham",
        "Kevin De Bruyne",
        "Rodri",
        "Ruben Dias",
        "Virgil van Dijk",
        "Thibaut Courtois",
        "Alisson",
        "Ederson",
        "Marc-Andre ter Stegen",
        "Gianluigi Donnarumma",
        "Jan Oblak",
        "Emiliano Martinez",
        "Mike Maignan",
        "David Raya",
        "William Saliba",
        "Marquinhos",
        "Antonio Rudiger",
        "Alessandro Bastoni",
        "Josko Gvardiol",
        "Kim Min Jae",
        "Cristian Romero",
        "Lisandro Martinez",
        "Trent Alexander-Arnold",
        "Achraf Hakimi",
        "Alphonso Davies",
        "Theo Hernandez",
        "Jules Kounde",
        "Andrew Robertson",
        "Florian Wirtz",
        "Jamal Musiala",
        "Bruno Fernandes",
        "Martin Odegaard",
        "Federico Valverde",
        "Pedri",
        "Declan Rice",
        "Bernardo Silva",
        "Joshua Kimmich",
        "Nicolo Barella",
        "Luka Modric",
        "Frenkie de Jong",
        "Hakan Calhanoglu",
        "Gavi",
        "Eduardo Camavinga",
        "Aurelien Tchouameni",
        "Alexis Mac Allister",
        "Enzo Fernandez",
        "Moises Caicedo",
        "Ryan Gravenberch",
        "Dominik Szoboszlai",
        "Khvicha Kvaratskhelia",
        "Bukayo Saka",
        "Phil Foden",
        "Son Heung Min",
        "Son Heung-min",
        "Cole Palmer",
        "Lamine Yamal",
        "Ousmane Dembele",
        "Rodrygo",
        "Rafael Leao",
        "Antoine Griezmann",
        "Lautaro Martinez",
        "Robert Lewandowski",
        "Julian Alvarez",
        "Victor Osimhen",
        "Alexander Isak",
        "Dusan Vlahovic",
        "Marcus Rashford",
        "Gabriel Martinelli",
        "Warren Zaire-Emery",
        "Pau Cubarsi",
        "Kenan Yildiz",
        "Lionel Messi",
        "Cristiano Ronaldo",
    )
)

# EA uses a few unlicensed club names.  Normalise them so the career timeline
# can recognise the real club parsed from Wikipedia.
CLUB_ALIASES = {
    "milano fc": "ac milan",
    "lombardia fc": "inter milan",
    "paris sg": "paris saint germain",
    "fc bayern munchen": "bayern munich",
    "man utd": "manchester united",
    "spurs": "tottenham hotspur",
    "atletico de madrid": "atletico madrid",
    "fc barcelona": "barcelona",
    "ssc napoli": "napoli",
    "as roma": "roma",
    "ac milan": "milan",
    "juventus fc": "juventus",
    "olympique de marseille": "marseille",
    "olympique lyonnais": "lyon",
    "s l benfica": "benfica",
    "fc porto": "porto",
    "galatasaray s k": "galatasaray",
    "fenerbahce s k": "fenerbahce",
    "besiktas j k": "besiktas",
    "tottenham hotspur f c": "tottenham hotspur",
    "manchester city f c": "manchester city",
    "liverpool f c": "liverpool",
    "arsenal f c": "arsenal",
    "chelsea f c": "chelsea",
    "newcastle united f c": "newcastle united",
    "lafc": "los angeles fc",
    "inter miami cf": "inter miami",
}

DIFFICULTY_BASE_SCORE = {"easy": 80, "medium": 120, "hard": 160}
DIFFICULTY_LABEL = {"easy": "Лёгкий", "medium": "Средний", "hard": "Сложный"}
MAX_ATTEMPTS_BY_DIFFICULTY = {"easy": 4, "medium": 3, "hard": 2}
MAX_TIME_BONUS = 60


@dataclass(frozen=True, slots=True)
class PoolEntry:
    card: PlayerCard
    player: PlayerCatalog
    career: tuple[PlayerCareerEntry, ...] = ()

    @property
    def player_id(self) -> str:
        return str(self.player.id)


def club_key(name: str | None) -> str:
    key = normalize_text(name or "")
    for suffix in (" f c", " fc", " cf", " s c", " s l", " a c", " ac", " club"):
        if key.endswith(suffix):
            key = key[: -len(suffix)]
            break
    return CLUB_ALIASES.get(key, key)


def player_difficulty(overall: int) -> str:
    if overall >= 90:
        return "easy"
    if overall >= 86:
        return "medium"
    return "hard"


def _is_popular(player: PlayerCatalog) -> bool:
    return (
        player.external_id in POPULAR_EXTERNAL_IDS
        or normalize_text(player.full_name) in POPULAR_NAMES
    )


def _sort_key(entry: PoolEntry) -> str:
    return entry.player_id


async def _career_map(
    db: AsyncSession, player_ids: Iterable[UUID]
) -> dict[UUID, tuple[PlayerCareerEntry, ...]]:
    ids = list(dict.fromkeys(player_ids))
    if not ids:
        return {}
    rows = (
        await db.execute(
            select(PlayerCareerEntry)
            .where(
                PlayerCareerEntry.player_id.in_(ids),
                PlayerCareerEntry.is_active.is_(True),
                PlayerCareerEntry.team_type == "club",
            )
            .order_by(
                PlayerCareerEntry.start_date.is_(None),
                PlayerCareerEntry.start_date,
                PlayerCareerEntry.end_date.is_(None),
                PlayerCareerEntry.end_date,
                PlayerCareerEntry.team_name,
            )
        )
    ).scalars()
    grouped: dict[UUID, list[PlayerCareerEntry]] = {}
    for row in rows:
        grouped.setdefault(row.player_id, []).append(row)
    return {key: tuple(value) for key, value in grouped.items()}


async def load_pool(db: AsyncSession, *, require_career: bool = False) -> list[PoolEntry]:
    """Return eligible cards, one per player, with optional career data."""

    rows = (
        await db.execute(
            select(PlayerCard, PlayerCatalog)
            .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
            .where(
                PlayerCard.is_active.is_(True),
                PlayerCatalog.is_active.is_(True),
                PlayerCard.overall_rating >= MIN_OVERALL,
            )
            .order_by(
                PlayerCatalog.id,
                PlayerCard.overall_rating.desc(),
                PlayerCard.id,
            )
        )
    ).all()

    # A player may own several cards (base/special).  Keep the best one.
    best_by_player: dict[UUID, tuple[PlayerCard, PlayerCatalog]] = {}
    for card, player in rows:
        current = best_by_player.get(player.id)
        if current is None or card.overall_rating > current[0].overall_rating:
            best_by_player[player.id] = (card, player)

    curated = [(card, player) for card, player in best_by_player.values() if _is_popular(player)]
    # Tests and fresh installations may not contain the EA catalog.  Falling
    # back to the OVR-gated local cards keeps the games playable while the real
    # catalog is still OVR-filtered.
    selected = curated if len(curated) >= 2 else list(best_by_player.values())

    careers = await _career_map(db, (player.id for _, player in selected))
    entries = [
        PoolEntry(
            card=card,
            player=player,
            career=careers.get(player.id, ()),
        )
        for card, player in selected
    ]
    if require_career:
        entries = [entry for entry in entries if len(entry.career) >= 2]
    entries.sort(key=_sort_key)
    return entries


async def recent_player_ids(
    db: AsyncSession,
    *,
    user_id: UUID,
    game_code: str,
    limit: int = 10,
) -> list[str]:
    rows = (
        await db.execute(
            select(GameSession.state)
            .join(GameType, GameSession.game_type_id == GameType.id)
            .where(
                GameSession.user_id == user_id,
                GameType.code == game_code,
            )
            .order_by(GameSession.started_at.desc())
            .limit(limit)
        )
    ).scalars()
    seen: list[str] = []
    for state in rows:
        if not isinstance(state, dict):
            continue
        player_id = state.get("player_id")
        if player_id:
            seen.append(str(player_id))
        for used in state.get("used_player_ids", []):
            used_id = str(used)
            if used_id not in seen:
                seen.append(used_id)
    return seen


async def select_entry(
    db: AsyncSession,
    *,
    game_code: str,
    mode: str,
    user_id: UUID,
    exclude_ids: Iterable[str] = (),
    require_career: bool = False,
) -> PoolEntry:
    pool = await load_pool(db, require_career=require_career)
    if not pool:
        raise ConflictError("No eligible players for this game", code="GAME_UNAVAILABLE")

    excluded = {str(value) for value in exclude_ids}
    if mode != "daily":
        excluded.update(await recent_player_ids(db, user_id=user_id, game_code=game_code))
        candidates = [entry for entry in pool if entry.player_id not in excluded]
        if not candidates:
            # The pool is small: avoid only the current run's players.
            candidates = [
                entry
                for entry in pool
                if entry.player_id not in {str(value) for value in exclude_ids}
            ] or pool
        return secrets.choice(candidates)

    daily = list(pool)
    daily_rng(game_code).shuffle(daily)
    return daily[0]


def career_payload(entry: PoolEntry) -> list[dict[str, Any]]:
    """Public chronology for Guess the Player (no nationality team rows)."""

    clubs = list(entry.career)
    current_name = (entry.card.club_name or entry.player.current_club or "").strip()
    current_key = club_key(current_name)
    known = {club_key(row.team_name) for row in clubs}
    if current_key and current_key not in known:
        clubs.append(
            PlayerCareerEntry(
                player_id=entry.player.id,
                team_name=current_name,
                team_type="club",
                league=entry.card.league_name or entry.player.league,
                start_date=None,
                end_date=None,
                source="card-snapshot",
                is_active=True,
            )
        )

    rows = sorted(
        clubs,
        key=lambda row: (
            row.start_date is None,
            row.start_date or date.max,
            row.end_date or date.max,
            row.team_name,
        ),
    )

    # Wikipedia occasionally contains a stale open-ended loan row.  If the
    # actual current club is known, keep only the open-ended row that matches
    # it; the other rows must have an end date to be shown.
    current_rows = {
        id(row)
        for row in rows
        if row.end_date is None and club_key(row.team_name) == current_key
    }
    if current_rows:
        rows = [
            row
            for row in rows
            if row.end_date is not None or id(row) in current_rows
        ]

    merged: list[dict[str, Any]] = []
    for row in rows:
        team = (row.team_name or "").strip()
        if not team:
            continue
        start_year = row.start_date.year if row.start_date else None
        end_year = row.end_date.year if row.end_date else None
        loan = "loan" in team.lower()
        key = club_key(team)
        if merged and merged[-1]["key"] == key:
            previous = merged[-1]
            starts = [value for value in (previous["start_year"], start_year) if value is not None]
            previous["start_year"] = min(starts) if starts else None
            if previous["end_year"] is None or end_year is None:
                previous["end_year"] = None
            else:
                previous["end_year"] = max(previous["end_year"], end_year)
            previous["loan"] = previous["loan"] or loan
            continue
        merged.append(
            {
                "key": key,
                "team": team,
                "league": row.league,
                "start_year": start_year,
                "end_year": end_year,
                "loan": loan,
            }
        )

    payload: list[dict[str, Any]] = []
    last_index = len(merged) - 1
    for index, item in enumerate(merged):
        start_year = item["start_year"]
        end_year = item["end_year"]
        is_last = index == last_index
        current = is_last and end_year is None
        if start_year and end_year and start_year != end_year:
            years = f"{start_year}–{end_year}"
        elif start_year:
            years = f"{start_year}–н.в." if current else str(start_year)
        else:
            years = ""
        payload.append(
            {
                "team": item["team"],
                "league": item["league"],
                "start_year": start_year,
                "end_year": end_year,
                "years": years,
                "loan": item["loan"],
                "current": current,
            }
        )
    return payload


def career_is_complete(entry: PoolEntry) -> bool:
    return len(entry.career) >= 2


def start_year(entry: PlayerCareerEntry) -> date | None:
    return entry.start_date
