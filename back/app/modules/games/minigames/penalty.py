import secrets
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.penalty_logic import (
    DEFAULT_DIFFICULTY,
    DIFFICULTY_PROFILES,
    MAX_SHOTS,
    SECTORS,
    UnknownDifficultyError,
    choose_keeper_sector,
    normalize_difficulty,
)
from app.modules.games.models import GameSession

KEEPER_ZONES = 3
KEEPER_GUESS_BONUS = 40
STREAK_STEP_BONUS = 25
PERFECT_BONUS = 500


def _random_unit() -> float:
    return secrets.randbelow(1000) / 1000


def _random_sector() -> int:
    return secrets.randbelow(SECTORS)


class PenaltyGame(BaseMiniGame):
    code = "penalty"
    modes = tuple(DIFFICULTY_PROFILES)
    default_mode = DEFAULT_DIFFICULTY

    def normalize_mode(self, mode: str | None) -> str:
        try:
            return normalize_difficulty(mode)
        except UnknownDifficultyError as exc:
            raise BadRequestError(
                "Unsupported game mode", code="INVALID_MODE"
            ) from exc

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        difficulty = normalize_difficulty(mode)
        profile = DIFFICULTY_PROFILES[difficulty]
        return {
            "mode": difficulty,
            "difficulty": difficulty,
            "difficulty_label": profile.label,
            # Seconds the frontend uses to animate the keeper's dive.
            "keeper_speed": profile.reaction,
            "shots": 0,
            "max_shots": MAX_SHOTS,
            "goals": 0,
            "saves": 0,
            "streak": 0,
            "best_streak": 0,
            "keeper_guesses": 0,
            "keeper_guesses_correct": 0,
            "score": 0,
            "log": [],
            "finished": False,
        }

    async def handle_action(
        self,
        db: AsyncSession,
        session: GameSession,
        action: str,
        payload: dict[str, Any],
    ) -> ActionOutcome:
        if action != "shoot":
            raise BadRequestError(
                "Unknown penalty action", code="UNKNOWN_ACTION"
            )

        sector = payload.get("sector")
        if (
            isinstance(sector, bool)
            or not isinstance(sector, int)
            or sector < 0
            or sector >= SECTORS
        ):
            raise BadRequestError(
                "Sector must be an integer from 0 to 8",
                code="INVALID_SECTOR",
            )

        keeper_guess = payload.get("keeper_guess")
        if keeper_guess is not None and (
            isinstance(keeper_guess, bool)
            or not isinstance(keeper_guess, int)
            or keeper_guess < 0
            or keeper_guess >= KEEPER_ZONES
        ):
            raise BadRequestError(
                "keeper_guess must be 0 (left), 1 (centre) or 2 (right)",
                code="INVALID_KEEPER_GUESS",
            )

        state = dict(session.state)
        if state.get("finished"):
            return ActionOutcome(state=state, finished=True)

        try:
            difficulty = normalize_difficulty(
                state.get("difficulty") or state.get("mode")
            )
        except UnknownDifficultyError:
            difficulty = DEFAULT_DIFFICULTY
        profile = DIFFICULTY_PROFILES[difficulty]
        history = list(state.get("log", []))

        keeper_sector, keeper_read = choose_keeper_sector(
            difficulty=difficulty,
            shot_sector=sector,
            history=history,
            read_roll=_random_unit(),
            centre_roll=_random_unit(),
            random_sector=_random_sector(),
        )

        goal = sector != keeper_sector
        keeper_zone = keeper_sector % KEEPER_ZONES
        keeper_guess_correct = (
            keeper_guess is not None and keeper_guess == keeper_zone
        )
        shots = int(state["shots"]) + 1
        goals = int(state["goals"]) + (1 if goal else 0)
        streak = int(state.get("streak", 0)) + 1 if goal else 0
        best_streak = max(int(state.get("best_streak", 0)), streak)
        history.append(
            {
                "shot": shots,
                "sector": sector,
                "keeper_sector": keeper_sector,
                "keeper_zone": keeper_zone,
                "keeper_guess": keeper_guess,
                "keeper_guess_correct": keeper_guess_correct,
                "goal": goal,
                "streak": streak,
                "keeper_read": keeper_read,
            }
        )

        score = int(state.get("score", 0))
        if goal:
            goal_points = 100 + max(0, streak - 1) * STREAK_STEP_BONUS
            score += goal_points
        if keeper_guess_correct:
            score += KEEPER_GUESS_BONUS

        state["difficulty"] = difficulty
        state["difficulty_label"] = profile.label
        state["keeper_speed"] = profile.reaction
        state["shots"] = shots
        state["goals"] = goals
        state["saves"] = shots - goals
        state["streak"] = streak
        state["best_streak"] = best_streak
        if keeper_guess is not None:
            state["keeper_guesses"] = int(
                state.get("keeper_guesses", 0)
            ) + 1
        if keeper_guess_correct:
            state["keeper_guesses_correct"] = int(
                state.get("keeper_guesses_correct", 0)
            ) + 1
        state["log"] = history
        state["score"] = score

        if shots >= int(state["max_shots"]):
            if goals == MAX_SHOTS:
                state["score"] = int(state["score"]) + PERFECT_BONUS
            state["finished"] = True

        return ActionOutcome(
            state=state,
            finished=bool(state["finished"]),
            message="Goal!" if goal else "Saved",
        )

    def public_state(self, state: dict[str, Any]) -> dict[str, Any]:
        public = dict(state)
        shots = int(public.get("shots", 0))
        goals = int(public.get("goals", 0))
        public["saves"] = shots - goals
        public["accuracy"] = (
            round(goals / shots * 100, 1) if shots else 0.0
        )
        public["keeper_guess_accuracy"] = (
            round(
                int(public.get("keeper_guesses_correct", 0))
                / int(public.get("keeper_guesses", 1))
                * 100,
                1,
            )
            if int(public.get("keeper_guesses", 0))
            else 0.0
        )
        return public

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        shots = int(state.get("shots", 0))
        goals = int(state.get("goals", 0))
        try:
            difficulty = normalize_difficulty(
                state.get("difficulty") or state.get("mode")
            )
        except UnknownDifficultyError:
            difficulty = DEFAULT_DIFFICULTY
        return {
            "score": self.final_score(state),
            "goals": goals,
            "shots": shots,
            "saves": shots - goals,
            "accuracy": (
                round(goals / shots * 100, 1) if shots else 0.0
            ),
            "difficulty": difficulty,
            "difficulty_label": DIFFICULTY_PROFILES[
                difficulty
            ].label,
            "keeper_speed": DIFFICULTY_PROFILES[difficulty].reaction,
            "streak": state.get("streak", 0),
            "best_streak": state.get("best_streak", 0),
            "keeper_guesses": state.get("keeper_guesses", 0),
            "keeper_guesses_correct": state.get(
                "keeper_guesses_correct", 0
            ),
            "keeper_guess_accuracy": (
                round(
                    int(state.get("keeper_guesses_correct", 0))
                    / int(state.get("keeper_guesses", 1))
                    * 100,
                    1,
                )
                if int(state.get("keeper_guesses", 0))
                else 0.0
            ),
            "log": state.get("log", []),
        }
