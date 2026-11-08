from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.common import (
    answers_match,
    get_player,
    pick_players,
    player_hints,
)
from app.modules.games.models import GameSession

MAX_HINTS = 5
MAX_ATTEMPTS = 3

DIFFICULTY_PROFILES: dict[str, dict[str, Any]] = {
    "easy": {
        "label": "Лёгкая",
        "base_score": 90,
        "attempts": 4,
        "penalty_multiplier": 0.75,
    },
    "medium": {
        "label": "Средняя",
        "base_score": 100,
        "attempts": 3,
        "penalty_multiplier": 1.0,
    },
    "hard": {
        "label": "Сложная",
        "base_score": 130,
        "attempts": 2,
        "penalty_multiplier": 1.25,
    },
}
DEFAULT_DIFFICULTY = "medium"


def _difficulty_profile(difficulty: str | None) -> tuple[str, dict[str, Any]]:
    key = (difficulty or DEFAULT_DIFFICULTY).strip().lower()
    if key not in DIFFICULTY_PROFILES:
        key = DEFAULT_DIFFICULTY
    return key, DIFFICULTY_PROFILES[key]


class HintAnswerGame(BaseMiniGame):
    modes = ("classic", "daily")
    default_mode = "classic"
    hint_penalty = 20

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        players = await pick_players(db, 1, mode, self.code)
        if not players:
            raise ConflictError(
                "No players available for this game",
                code="GAME_UNAVAILABLE",
            )
        player = players[0]
        hints = (await player_hints(db, player))[:MAX_HINTS]
        if len(hints) < 2:
            hints.append("Загадочный футболист")

        difficulty, profile = _difficulty_profile(
            (options or {}).get("difficulty")
        )
        penalty = max(
            1,
            round(self.hint_penalty * profile["penalty_multiplier"]),
        )
        return {
            "mode": mode,
            "difficulty": difficulty,
            "difficulty_label": profile["label"],
            "base_score": profile["base_score"],
            "hint_penalty": penalty,
            "player_id": str(player.id),
            "player_name": player.full_name,
            "hints": hints,
            "hints_revealed": 1,
            "attempts": 0,
            "max_attempts": int(profile["attempts"]),
            "score": 0,
            "finished": False,
        }

    def _score(
        self, state: dict[str, Any], hints_revealed: int
    ) -> int:
        base = int(state.get("base_score", 100))
        penalty = int(state.get("hint_penalty", self.hint_penalty))
        attempts = int(state.get("attempts", 0))
        return max(
            10,
            base - penalty * (hints_revealed - 1) - attempts * 5,
        )

    async def handle_action(
        self,
        db: AsyncSession,
        session: GameSession,
        action: str,
        payload: dict[str, Any],
    ) -> ActionOutcome:
        state = dict(session.state)
        if state.get("finished"):
            return ActionOutcome(state=state, finished=True)

        if action == "reveal_hint":
            revealed = int(state["hints_revealed"])
            if revealed < len(state["hints"]):
                state["hints_revealed"] = revealed + 1
            return ActionOutcome(
                state=state,
                finished=False,
                message="Hint revealed",
            )

        if action != "answer":
            raise BadRequestError(
                "Unknown game action", code="UNKNOWN_ACTION"
            )

        answer = payload.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise BadRequestError(
                "Answer is required", code="INVALID_ANSWER"
            )

        player = await get_player(db, state["player_id"])
        if answers_match(answer, player):
            state["score"] = self._score(
                state, int(state["hints_revealed"])
            )
            state["finished"] = True
            return ActionOutcome(
                state=state, finished=True, message="Correct answer"
            )

        state["attempts"] = int(state["attempts"]) + 1
        if state["attempts"] >= int(state["max_attempts"]):
            state["score"] = 0
            state["finished"] = True
            return ActionOutcome(
                state=state, finished=True, message="No attempts left"
            )

        return ActionOutcome(
            state=state, finished=False, message="Wrong answer"
        )

    def public_state(self, state: dict[str, Any]) -> dict[str, Any]:
        revealed = int(state.get("hints_revealed", 1))
        hints = list(state.get("hints", []))
        data: dict[str, Any] = {
            "mode": state.get("mode"),
            "difficulty": state.get("difficulty", DEFAULT_DIFFICULTY),
            "difficulty_label": state.get(
                "difficulty_label", "Средняя"
            ),
            "hint_penalty": state.get(
                "hint_penalty", self.hint_penalty
            ),
            "hints": hints[:revealed],
            "hints_total": len(hints),
            "hints_revealed": revealed,
            "attempts": state.get("attempts", 0),
            "max_attempts": state.get("max_attempts", MAX_ATTEMPTS),
            "potential_score": max(
                10,
                int(state.get("base_score", 100))
                - int(state.get("hint_penalty", self.hint_penalty))
                * (revealed - 1)
                - int(state.get("attempts", 0)) * 5,
            ),
            "score": state.get("score", 0),
            "finished": state.get("finished", False),
        }
        if state.get("finished"):
            data["answer"] = state.get("player_name")
        return data

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        return {
            "score": self.final_score(state),
            "answer": state.get("player_name"),
            "player_id": state.get("player_id"),
            "hints_revealed": state.get("hints_revealed", 1),
            "attempts": state.get("attempts", 0),
            "max_attempts": state.get("max_attempts", MAX_ATTEMPTS),
            "difficulty": state.get("difficulty", DEFAULT_DIFFICULTY),
            "difficulty_label": state.get("difficulty_label", "Средняя"),
        }


class GuessThePlayerGame(HintAnswerGame):
    code = "guess_player"
    hint_penalty = 20


class MysteryPlayerGame(HintAnswerGame):
    code = "mystery_player"
    hint_penalty = 15
