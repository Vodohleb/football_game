import random
import secrets
import unicodedata
from difflib import SequenceMatcher
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.modules.cards.models import PlayerCard
from app.modules.players.models import (
    PlayerCareerEntry,
    PlayerCatalog,
    PlayerFact,
)
from app.utils.text import transliterate_cyrillic
from app.utils.time import utcnow

STAT_NAMES: tuple[str, ...] = (
    "pace",
    "shooting",
    "passing",
    "dribbling",
    "defending",
    "physical",
    "overall_rating",
)


def normalize_text(value: str) -> str:
    normalized = unicodedata.normalize(
        "NFKD", transliterate_cyrillic(value)
    )
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    return " ".join(
        "".join(
            character if character.isalnum() else " "
            for character in ascii_value.lower()
        ).split()
    )


def acceptable_answers(player: PlayerCatalog) -> set[str]:
    candidates = {
        normalize_text(player.full_name),
        normalize_text(player.short_name),
    }
    parts = player.full_name.split()
    if parts:
        candidates.add(normalize_text(parts[-1]))
    return {candidate for candidate in candidates if candidate}


def answers_match(answer: str, player: PlayerCatalog) -> bool:
    normalized = normalize_text(answer)
    if not normalized:
        return False
    candidates = acceptable_answers(player)
    if normalized in candidates:
        return True
    return any(
        SequenceMatcher(None, normalized, candidate).ratio() >= 0.9
        for candidate in candidates
    )


def card_position(
    card: PlayerCard, player: PlayerCatalog
) -> str:
    return card.position or player.primary_position


def card_snapshot(
    card: PlayerCard, player: PlayerCatalog
) -> dict[str, Any]:
    return {
        "card_id": str(card.id),
        "card_name": card.card_name,
        "player_id": str(player.id),
        "player_name": player.short_name,
        "player_full_name": player.full_name,
        "nationality": player.nationality,
        "position": card_position(card, player),
        "club": player.current_club,
        "league": player.league,
        "rarity": card.rarity,
        "overall_rating": card.overall_rating,
        "photo_url": player.photo_url,
        "stats": {
            "pace": card.pace,
            "shooting": card.shooting,
            "passing": card.passing,
            "dribbling": card.dribbling,
            "defending": card.defending,
            "physical": card.physical,
            "overall_rating": card.overall_rating,
        },
    }


async def player_hints(
    db: AsyncSession, player: PlayerCatalog
) -> list[str]:
    hints = [
        f"Гражданство: {player.nationality}",
        f"Позиция: {player.primary_position}",
    ]
    if player.birth_date is not None:
        hints.append(f"Год рождения: {player.birth_date.year}")
    hints.append(f"Клуб: {player.current_club}")
    hints.append(f"Лига: {player.league}")

    career = await db.execute(
        select(PlayerCareerEntry)
        .where(
            PlayerCareerEntry.player_id == player.id,
            PlayerCareerEntry.is_active.is_(True),
        )
        .order_by(PlayerCareerEntry.start_date)
        .limit(2)
    )
    hints.extend(
        f"Выступал за {entry.team_name}" for entry in career.scalars().all()
    )

    facts = await db.execute(
        select(PlayerFact)
        .where(
            PlayerFact.player_id == player.id,
            PlayerFact.is_active.is_(True),
        )
        .limit(2)
    )
    hints.extend(fact.text for fact in facts.scalars().all())

    unique: list[str] = []
    for hint in hints:
        if hint not in unique:
            unique.append(hint)
    return unique


def daily_rng(code: str, *parts: Any) -> random.Random:
    seed = ":".join([utcnow().date().isoformat(), code, *map(str, parts)])
    return random.Random(seed)


def shuffle_rows(rows: list[Any], mode: str, code: str) -> list[Any]:
    shuffled = list(rows)
    if mode == "daily":
        daily_rng(code).shuffle(shuffled)
    else:
        secrets.SystemRandom().shuffle(shuffled)
    return shuffled


async def pick_players(
    db: AsyncSession, count: int, mode: str, code: str
) -> list[PlayerCatalog]:
    result = await db.execute(
        select(PlayerCatalog)
        .where(PlayerCatalog.is_active.is_(True))
        .order_by(PlayerCatalog.id)
    )
    players = list(result.scalars().all())
    return shuffle_rows(players, mode, code)[:count]


async def pick_cards(
    db: AsyncSession, count: int, mode: str, code: str
) -> list[tuple[PlayerCard, PlayerCatalog]]:
    result = await db.execute(
        select(PlayerCard, PlayerCatalog)
        .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
        .where(
            PlayerCard.is_active.is_(True),
            PlayerCatalog.is_active.is_(True),
        )
        .order_by(PlayerCard.id)
    )
    rows = [(card, player) for card, player in result.all()]
    return shuffle_rows(rows, mode, code)[:count]


async def get_player(
    db: AsyncSession, player_id: str
) -> PlayerCatalog:
    try:
        parsed = UUID(player_id)
    except ValueError as exc:
        raise ConflictError(
            "Player not found", code="INVALID_PLAYER"
        ) from exc
    player = await db.get(PlayerCatalog, parsed)
    if player is None or not player.is_active:
        raise ConflictError("Player not found", code="INVALID_PLAYER")
    return player
