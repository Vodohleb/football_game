"""Centralized, versioned rating calculation.

No licensed EA ratings source is assumed. When real provider statistics are not
available, attributes are derived deterministically from the player's profile
and position profile, so re-imports produce stable values.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date

from app.modules.players.importers.base import PlayerRecord

FORMULA_VERSION = "fpg-rating-v1"
MIN_ATTRIBUTE = 1
MAX_ATTRIBUTE = 99

# Average stat line for an 80 OVR player at each position.
POSITION_PROFILES: dict[str, tuple[int, int, int, int, int, int]] = {
    "GK": (58, 24, 58, 48, 22, 80),
    "CB": (64, 40, 62, 55, 84, 86),
    "LB": (82, 48, 70, 72, 74, 72),
    "RB": (82, 50, 70, 72, 74, 72),
    "LWB": (85, 52, 72, 75, 70, 70),
    "RWB": (85, 52, 72, 75, 70, 70),
    "CDM": (68, 60, 74, 70, 82, 82),
    "CM": (72, 70, 82, 80, 72, 74),
    "CAM": (78, 80, 84, 88, 50, 66),
    "LM": (86, 72, 78, 84, 48, 64),
    "RM": (86, 72, 78, 84, 48, 64),
    "LW": (91, 82, 76, 89, 40, 62),
    "RW": (90, 84, 76, 88, 40, 62),
    "CF": (84, 88, 76, 86, 42, 72),
    "ST": (86, 92, 68, 82, 38, 78),
}

GOALKEEPER_PROFILE = {
    "goalkeeper_diving": 80,
    "goalkeeper_handling": 78,
    "goalkeeper_kicking": 70,
    "goalkeeper_reflexes": 82,
    "goalkeeper_speed": 55,
    "goalkeeper_positioning": 79,
}

TOP_LEAGUES = {
    "premier league",
    "la liga",
    "serie a",
    "bundesliga",
    "ligue 1",
    "eredivisie",
    "primeira liga",
    "uefa champions league",
}


def _clamp(value: int) -> int:
    return max(MIN_ATTRIBUTE, min(MAX_ATTRIBUTE, value))


def _seed(record: PlayerRecord) -> int:
    digest = hashlib.sha256(
        f"{record.provider}:{record.external_id}:{record.full_name}".encode()
    ).hexdigest()
    return int(digest[:8], 16)


def _age(record: PlayerRecord) -> int | None:
    if record.birth_date is None:
        return None
    today = date.today()
    return (
        today.year
        - record.birth_date.year
        - ((today.month, today.day) < (record.birth_date.month, record.birth_date.day))
    )


def estimate_overall(record: PlayerRecord) -> int:
    base = 62 + _seed(record) % 20
    if record.league.strip().lower() in TOP_LEAGUES:
        base += 4
    age = _age(record)
    if age is not None:
        if age <= 21:
            base -= 3
        elif age >= 34:
            base -= 4
        elif 24 <= age <= 30:
            base += 2
    if record.nationality and record.nationality.lower() in {
        "brazil",
        "argentina",
        "france",
        "spain",
        "england",
        "portugal",
        "germany",
    }:
        base += 1
    return _clamp(base)


def _offset_profile(
    profile: tuple[int, int, int, int, int, int], overall: int
) -> tuple[int, int, int, int, int, int]:
    delta = overall - 80
    a, b, c, d, e, f = profile
    return (
        _clamp(a + delta),
        _clamp(b + delta),
        _clamp(c + delta),
        _clamp(d + delta),
        _clamp(e + delta),
        _clamp(f + delta),
    )


def attributes_from_overall(
    position: str, overall: int, *, variation_seed: int = 0
) -> dict[str, int]:
    """Build a stat line for a known OVR (used by curated seeds)."""
    base = _offset_profile(
        POSITION_PROFILES.get(position, POSITION_PROFILES["CM"]), overall
    )
    stats = {
        "overall_rating": _clamp(overall),
        "pace": base[0],
        "shooting": base[1],
        "passing": base[2],
        "dribbling": base[3],
        "defending": base[4],
        "physical": base[5],
    }
    if variation_seed:
        for index, key in enumerate(
            ("pace", "shooting", "passing", "dribbling", "defending", "physical")
        ):
            jitter = ((variation_seed >> (index * 3)) % 5) - 2
            stats[key] = _clamp(stats[key] + jitter)
    if position == "GK":
        for key, value in GOALKEEPER_PROFILE.items():
            stats[key] = _clamp(value + (overall - 80))
    return stats


def calculate_attributes(record: PlayerRecord) -> dict[str, int]:
    overall = estimate_overall(record)
    pace, shooting, passing, dribbling, defending, physical = _offset_profile(
        POSITION_PROFILES.get(record.primary_position, POSITION_PROFILES["CM"]),
        overall,
    )
    attributes: dict[str, int] = {
        "overall_rating": overall,
        "pace": pace,
        "shooting": shooting,
        "passing": passing,
        "dribbling": dribbling,
        "defending": defending,
        "physical": physical,
    }
    if record.primary_position == "GK":
        for key, value in GOALKEEPER_PROFILE.items():
            attributes[key] = _clamp(value + (overall - 80))
    return attributes


def rarity_for(overall: int) -> str:
    if overall >= 90:
        return "legend"
    if overall >= 87:
        return "icon"
    if overall >= 84:
        return "world_class"
    if overall >= 78:
        return "special"
    if overall >= 72:
        return "rare"
    return "common"


@dataclass(slots=True)
class CardDraft:
    overall_rating: int
    stats: dict[str, int]
    rarity: str
    card_design: str


def build_card_draft(record: PlayerRecord) -> CardDraft:
    attributes = calculate_attributes(record)
    overall = attributes["overall_rating"]
    rarity = rarity_for(overall)
    return CardDraft(
        overall_rating=overall,
        stats=attributes,
        rarity=rarity,
        card_design=rarity,
    )
