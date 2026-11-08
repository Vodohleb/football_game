"""Configurable rules for Draft Challenge.

Balance can be tuned here without touching the frontend. The handler stores the
resulting numbers in session state so a completed draft can always be audited.
"""

from dataclasses import dataclass, field
from typing import Any

DRAFT_MODES: tuple[str, ...] = ("classic", "daily", "challenge", "club", "pvp")
DEFAULT_DIFFICULTY = "medium"

DIFFICULTIES: dict[str, dict[str, Any]] = {
    "easy": {
        "label": "Лёгкая",
        "description": "Более щедрые награды и меньше риска.",
        "reward_multiplier": 0.8,
    },
    "medium": {
        "label": "Средняя",
        "description": "Стандартный баланс наград и сложности.",
        "reward_multiplier": 1.0,
    },
    "hard": {
        "label": "Сложная",
        "description": "Максимальные награды за собранный состав.",
        "reward_multiplier": 1.3,
    },
}

CHEMISTRY_CONFIG: dict[str, Any] = {
    "base": 35.0,
    "scale": 65.0,
    "position_exact": 6.0,
    "position_compatible": 3.0,
    "same_nationality": 2.0,
    "same_club": 5.0,
    "same_league": 1.0,
    "nation_cap": 4,
    "club_cap": 3,
    "league_cap": 6,
    "captain_nation": 2.0,
    "captain_league": 1.0,
    "captain_club": 3.0,
    # Theoretical maximum per player: position + nation + club + league caps.
    "max_raw_per_player": 35.0,
}

RATING_WEIGHTS: dict[str, float] = {
    "average_ovr": 0.55,
    "chemistry": 0.20,
    "balance": 0.15,
    "position": 0.10,
}

REWARD_CONFIG: dict[str, Any] = {
    "challenge_bonus": 1.35,
    "challenge_fail": 0.5,
    "daily_bonus": 1.25,
    "club_bonus": 1.1,
    "pvp_bonus": 1.05,
    "full_reward_runs_per_day": 3,
    "farm_coins": 0.3,
    "farm_xp": 0.0,
}

CAPTAIN_BONUSES: dict[str, dict[str, Any]] = {
    "nation": {
        "label": "Лидер нации",
        "description": "Дополнительная сыгранность с игроками своей страны.",
    },
    "league": {
        "label": "Лидер лиги",
        "description": "Дополнительная сыгранность с игроками своей лиги.",
    },
    "club": {
        "label": "Лидер клуба",
        "description": "Дополнительная сыгранность с одноклубниками.",
    },
    "attack": {
        "label": "Атакующий капитан",
        "description": "Бонус к рейтингу атаки.",
    },
    "defense": {
        "label": "Оборонительный капитан",
        "description": "Бонус к рейтингу защиты.",
    },
}

CAPTAIN_BONUS_ORDER: tuple[str, ...] = tuple(CAPTAIN_BONUSES)


@dataclass(frozen=True, slots=True)
class DraftChallenge:
    code: str
    title: str
    description: str
    rule: str
    target: Any = None
    extra: dict[str, Any] = field(default_factory=dict)


CHALLENGES: dict[str, DraftChallenge] = {
    "premier_league": DraftChallenge(
        code="premier_league",
        title="Только АПЛ",
        description="Соберите всех 11 футболистов из Premier League.",
        rule="league_only",
        target="Premier League",
    ),
    "one_nation": DraftChallenge(
        code="one_nation",
        title="Одна страна",
        description="Все футболисты состава должны быть из одной страны.",
        rule="one_nation",
        target=1,
    ),
    "under_85": DraftChallenge(
        code="under_85",
        title="Не выше 85",
        description="Каждый футболист должен иметь OVR не выше 85.",
        rule="max_rating",
        target=85,
    ),
    "budget": DraftChallenge(
        code="budget",
        title="Бюджетный состав",
        description="Суммарный OVR состава не должен превышать 950.",
        rule="max_total_rating",
        target=950,
    ),
    "five_leagues": DraftChallenge(
        code="five_leagues",
        title="Пять лиг",
        description="В составе должны быть игроки минимум из пяти разных лиг.",
        rule="min_leagues",
        target=5,
    ),
    "chemistry_70": DraftChallenge(
        code="chemistry_70",
        title="Сыгранность 70+",
        description="Соберите состав с Chemistry не ниже 70.",
        rule="min_chemistry",
        target=70,
    ),
}

DEFAULT_CHALLENGE = "premier_league"


def challenge_or_default(code: str | None) -> DraftChallenge:
    normalized = (code or DEFAULT_CHALLENGE).strip().lower()
    return CHALLENGES.get(normalized, CHALLENGES[DEFAULT_CHALLENGE])


def evaluate_challenge(
    challenge: DraftChallenge,
    picks: list[dict[str, Any]],
    chemistry: int,
) -> list[dict[str, Any]]:
    """Return a machine-readable checklist for the selected challenge."""

    if not picks:
        return [
            {
                "code": challenge.code,
                "title": challenge.title,
                "passed": False,
                "value": 0,
                "target": challenge.target,
                "description": challenge.description,
            }
        ]

    rule = challenge.rule
    if rule == "league_only":
        value = sum(
            1
            for pick in picks
            if str(pick.get("league") or "").strip().lower()
            == str(challenge.target).strip().lower()
        )
        passed = value == len(picks)
        display_value = value
        target = len(picks)
    elif rule == "one_nation":
        distinct = {str(pick.get("nationality") or "") for pick in picks}
        display_value = len(distinct)
        target = int(challenge.target)
        passed = display_value <= target
    elif rule == "max_rating":
        display_value = max(int(pick["overall_rating"]) for pick in picks)
        target = int(challenge.target)
        passed = display_value <= target
    elif rule == "max_total_rating":
        display_value = sum(int(pick["overall_rating"]) for pick in picks)
        target = int(challenge.target)
        passed = display_value <= target
    elif rule == "min_leagues":
        display_value = len(
            {str(pick.get("league") or "") for pick in picks}
        )
        target = int(challenge.target)
        passed = display_value >= target
    elif rule == "min_chemistry":
        display_value = chemistry
        target = int(challenge.target)
        passed = display_value >= target
    else:  # pragma: no cover - defensive fallback for future rules
        display_value = 0
        target = 0
        passed = False

    return [
        {
            "code": challenge.code,
            "title": challenge.title,
            "passed": passed,
            "value": display_value,
            "target": target,
            "description": challenge.description,
        }
    ]
