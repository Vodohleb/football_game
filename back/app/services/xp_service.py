from dataclasses import dataclass

DEFAULT_LEVEL_COEFFICIENT = 25
DEFAULT_MAX_LEVEL = 100


def level_threshold(level: int, coefficient: int = DEFAULT_LEVEL_COEFFICIENT) -> int:
    if level <= 1:
        return 0
    return coefficient * (level - 1) * (level + 2)


def level_for_xp(
    xp: int,
    coefficient: int = DEFAULT_LEVEL_COEFFICIENT,
    max_level: int = DEFAULT_MAX_LEVEL,
) -> int:
    if xp <= 0:
        return 1
    level = 1
    while level < max_level and xp >= level_threshold(level + 1, coefficient):
        level += 1
    return level


@dataclass(frozen=True, slots=True)
class XpProgress:
    level: int
    xp: int
    current_level_xp: int
    next_level_xp: int | None
    xp_to_next_level: int
    progress_percent: float


def xp_progress(
    xp: int,
    coefficient: int = DEFAULT_LEVEL_COEFFICIENT,
    max_level: int = DEFAULT_MAX_LEVEL,
) -> XpProgress:
    level = level_for_xp(xp, coefficient=coefficient, max_level=max_level)
    current_level_xp = level_threshold(level, coefficient)

    if level >= max_level:
        return XpProgress(
            level=level,
            xp=xp,
            current_level_xp=current_level_xp,
            next_level_xp=None,
            xp_to_next_level=0,
            progress_percent=100.0,
        )

    next_level_xp = level_threshold(level + 1, coefficient)
    span = next_level_xp - current_level_xp
    percent = round((xp - current_level_xp) / span * 100, 2) if span else 100.0

    return XpProgress(
        level=level,
        xp=xp,
        current_level_xp=current_level_xp,
        next_level_xp=next_level_xp,
        xp_to_next_level=next_level_xp - xp,
        progress_percent=percent,
    )
