"""Pure penalty keep-outcome logic with explicit difficulty profiles.

Kept free of FastAPI/SQLAlchemy imports so the balance can be unit-tested
without a database (tz_3.0, block 3.2). The handler in `penalty.py` only wires
these decisions to session state.
"""

from dataclasses import dataclass

MAX_SHOTS = 5
SECTORS = 9
CENTRE_SECTOR = 4
DEFAULT_DIFFICULTY = "medium"

# Legacy clients used "normal" / "hard"; keep them working (block 3.4).
LEGACY_ALIASES = {
    "normal": "medium",
}


@dataclass(frozen=True, slots=True)
class DifficultyProfile:
    key: str
    label: str
    read_chance: float
    reaction: float
    centre_bias: float = 0.0
    pattern_weight: float = 0.0


class UnknownDifficultyError(ValueError):
    """Raised when a client asks for a difficulty we do not support."""


DIFFICULTY_PROFILES: dict[str, DifficultyProfile] = {
    # Slow, predictable: mostly dives to the centre and rarely reads the shot.
    "easy": DifficultyProfile(
        key="easy",
        label="Лёгкая",
        read_chance=0.08,
        reaction=0.62,
        centre_bias=0.55,
    ),
    # Balanced default.
    "medium": DifficultyProfile(
        key="medium",
        label="Средняя",
        read_chance=0.30,
        reaction=0.48,
    ),
    # Faster reactions and fewer random errors.
    "hard": DifficultyProfile(
        key="hard",
        label="Сложная",
        read_chance=0.52,
        reaction=0.36,
    ),
    # Reads repeated sectors: the more you reuse a corner, the likelier a save.
    "expert": DifficultyProfile(
        key="expert",
        label="Эксперт",
        read_chance=0.68,
        reaction=0.26,
        pattern_weight=0.04,
    ),
}


def normalize_difficulty(mode: str | None) -> str:
    key = (mode or DEFAULT_DIFFICULTY).strip().lower()
    key = LEGACY_ALIASES.get(key, key)
    if key not in DIFFICULTY_PROFILES:
        raise UnknownDifficultyError(key)
    return key


def keeper_read_chance(
    difficulty: str,
    history: list[dict[str, object]],
    shot_sector: int,
) -> float:
    profile = DIFFICULTY_PROFILES[difficulty]
    chance = profile.read_chance
    if profile.pattern_weight:
        previous_uses = sum(
            1 for shot in history if shot.get("sector") == shot_sector
        )
        chance += min(0.18, previous_uses * profile.pattern_weight)
        if history and history[-1].get("sector") == shot_sector:
            chance += 0.06
    return min(0.95, chance)


def choose_keeper_sector(
    *,
    difficulty: str,
    shot_sector: int,
    history: list[dict[str, object]],
    read_roll: float,
    centre_roll: float,
    random_sector: int,
) -> tuple[int, bool]:
    """Return the keeper sector and whether the keeper actually read the shot."""
    chance = keeper_read_chance(difficulty, history, shot_sector)
    if read_roll < chance:
        return shot_sector, True

    profile = DIFFICULTY_PROFILES[difficulty]
    if centre_roll < profile.centre_bias:
        return CENTRE_SECTOR, False
    return random_sector, False
