"""Normalization helpers shared by provider adapters."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

POSITION_ALIASES: dict[str, str] = {
    "GOALKEEPER": "GK",
    "KEEPER": "GK",
    "DEFENDER": "CB",
    "CENTRE-BACK": "CB",
    "CENTER-BACK": "CB",
    "LEFT-BACK": "LB",
    "RIGHT-BACK": "RB",
    "LEFT BACK": "LB",
    "RIGHT BACK": "RB",
    "DEFENSIVE MIDFIELD": "CDM",
    "CENTRAL MIDFIELD": "CM",
    "MIDFIELDER": "CM",
    "ATTACKING MIDFIELD": "CAM",
    "LEFT WINGER": "LW",
    "RIGHT WINGER": "RW",
    "LEFT MIDFIELD": "LM",
    "RIGHT MIDFIELD": "RM",
    "CENTRE-FORWARD": "CF",
    "CENTER-FORWARD": "CF",
    "STRIKER": "ST",
    "FORWARD": "ST",
    "ATTACKER": "ST",
}

SECONDARY_ALIASES: dict[str, list[str]] = {
    "GK": [],
    "CB": ["CDM"],
    "LB": ["LWB", "LM"],
    "RB": ["RWB", "RM"],
    "LWB": ["LB", "LM"],
    "RWB": ["RB", "RM"],
    "CDM": ["CM", "CB"],
    "CM": ["CDM", "CAM"],
    "CAM": ["CM", "CF"],
    "LM": ["LW", "CM"],
    "RM": ["RW", "CM"],
    "LW": ["LM", "CF"],
    "RW": ["RM", "CF"],
    "CF": ["ST", "CAM"],
    "ST": ["CF"],
}


def normalize_position(value: str | None) -> str:
    if not value:
        return "CM"
    cleaned = value.strip().upper()
    if cleaned in SECONDARY_ALIASES:
        return cleaned
    return POSITION_ALIASES.get(cleaned, "CM")


def secondary_positions(primary: str) -> list[str]:
    return list(SECONDARY_ALIASES.get(primary, []))


def parse_date(value: Any) -> date | None:
    if not value:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    text = str(value).strip()
    if not text:
        return None
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    return None


def short_name(full_name: str) -> str:
    parts = [part for part in full_name.split() if part]
    if len(parts) < 2:
        return full_name
    return f"{parts[0][0]}. {' '.join(parts[1:])}"


def preferred_foot(value: Any) -> str | None:
    if not value:
        return None
    cleaned = str(value).strip().lower()
    if cleaned in {"left", "right", "both"}:
        return cleaned
    return None


def safe_int(value: Any, default: int | None = None) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def normalize_name(value: str) -> str:
    return " ".join(
        part
        for part in value.lower().replace("-", " ").replace("'", "").split()
        if part
    )
