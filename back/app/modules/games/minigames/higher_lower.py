import copy
import secrets
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.common import (
    STAT_NAMES,
    card_snapshot,
    daily_rng,
    pick_cards,
)
from app.modules.games.models import GameSession

TOTAL_ROUNDS = 7
POINTS_PER_CORRECT = 10
DECK_SIZE = 60


class HigherLowerGame(BaseMiniGame):
    code = "higher_lower"
    modes = ("classic", "endless", "daily")
    default_mode = "classic"

    def _choose_stat(self, mode: str, round_number: int) -> str:
        if mode == "daily":
            return daily_rng("higher_lower", round_number).choice(STAT_NAMES)
        return secrets.choice(STAT_NAMES)

    def _take_next(
        self,
        deck: list[dict[str, Any]],
        current: dict[str, Any],
        stat: str,
    ) -> dict[str, Any] | None:
        for index, card in enumerate(deck):
            if card["stats"][stat] != current["stats"][stat]:
                return deck.pop(index)
        return None

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        rows = await pick_cards(db, DECK_SIZE, mode, self.code)
        deck = [card_snapshot(card, player) for card, player in rows]
        if len(deck) < 2:
            raise ConflictError(
                "Not enough cards for this game", code="GAME_UNAVAILABLE"
            )

        current = deck.pop(0)
        stat = self._choose_stat(mode, 1)
        next_card = self._take_next(deck, current, stat)
        if next_card is None:
            raise ConflictError(
                "Not enough varied cards for this game",
                code="GAME_UNAVAILABLE",
            )

        return {
            "mode": mode,
            "round": 1,
            "total_rounds": TOTAL_ROUNDS,
            "score": 0,
            "mistakes": 0,
            "max_mistakes": 3 if mode == "endless" else 1,
            "streak": 0,
            "best_streak": 0,
            "correct_answers": 0,
            "multiplier": 1,
            "stat": stat,
            "current": current,
            "next": next_card,
            "deck": deck,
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
        if action != "guess":
            raise BadRequestError(
                "Unknown higher-lower action", code="UNKNOWN_ACTION"
            )

        if session.state.get("finished"):
            return ActionOutcome(state=dict(session.state), finished=True)

        state = {
            **session.state,
            "deck": list(session.state.get("deck", [])),
            "log": list(session.state.get("log", [])),
        }

        choice = payload.get("choice")
        if choice not in ("higher", "lower"):
            raise BadRequestError(
                "Choice must be higher or lower", code="INVALID_CHOICE"
            )

        stat = state["stat"]
        current_value = int(state["current"]["stats"][stat])
        next_value = int(state["next"]["stats"][stat])
        correct = (
            (choice == "higher" and next_value > current_value)
            or (choice == "lower" and next_value < current_value)
        )

        if correct:
            streak = int(state.get("streak", 0)) + 1
            multiplier = min(5, streak)
            points = POINTS_PER_CORRECT * multiplier
            state["score"] = int(state["score"]) + points
            state["streak"] = streak
            state["best_streak"] = max(
                int(state.get("best_streak", 0)), streak
            )
            state["correct_answers"] = int(
                state.get("correct_answers", 0)
            ) + 1
            state["multiplier"] = multiplier
        else:
            state["mistakes"] = int(state["mistakes"]) + 1
            state["streak"] = 0
            state["multiplier"] = 1
            points = 0

        log = list(state.get("log", []))
        log.append(
            {
                "round": state["round"],
                "stat": stat,
                "current_player": state["current"]["player_name"],
                "current_value": current_value,
                "next_player": state["next"]["player_name"],
                "next_value": next_value,
                "choice": choice,
                "correct": correct,
                "points": points,
                "multiplier": state.get("multiplier", 1),
                "streak": state.get("streak", 0),
            }
        )
        state["log"] = log

        state["finished"] = int(state["mistakes"]) >= int(
            state["max_mistakes"]
        ) or (
            state["mode"] != "endless"
            and int(state["round"]) >= int(state["total_rounds"])
        )

        if not state["finished"]:
            state["current"] = state["next"]
            state["round"] = int(state["round"]) + 1
            state["stat"] = self._choose_stat(
                state["mode"], int(state["round"])
            )
            next_card = self._take_next(
                state["deck"], state["current"], state["stat"]
            )
            if next_card is None:
                state["finished"] = True
            else:
                state["next"] = next_card

        return ActionOutcome(
            state=state,
            finished=bool(state["finished"]),
            message="Correct" if correct else "Wrong",
        )

    def public_state(self, state: dict[str, Any]) -> dict[str, Any]:
        stat = state.get("stat")
        next_card = copy.deepcopy(state.get("next"))
        if isinstance(next_card, dict) and not state.get("finished"):
            stats = next_card.get("stats", {})
            if stat in stats:
                stats[stat] = None
            if stat == "overall_rating":
                next_card["overall_rating"] = 0
        return {
            "mode": state.get("mode"),
            "round": state.get("round"),
            "total_rounds": state.get("total_rounds"),
            "score": state.get("score", 0),
            "mistakes": state.get("mistakes", 0),
            "max_mistakes": state.get("max_mistakes", 1),
            "streak": state.get("streak", 0),
            "best_streak": state.get("best_streak", 0),
            "correct_answers": state.get("correct_answers", 0),
            "multiplier": state.get("multiplier", 1),
            "stat": stat,
            "current": copy.deepcopy(state.get("current")),
            "next": next_card,
            "log": copy.deepcopy(state.get("log", [])),
            "finished": state.get("finished", False),
        }

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        rounds = len(state.get("log", []))
        correct = int(state.get("correct_answers", 0))
        return {
            "score": self.final_score(state),
            "rounds_played": rounds,
            "correct_answers": correct,
            "mistakes": state.get("mistakes", 0),
            "best_streak": state.get("best_streak", 0),
            "accuracy": (
                round(correct / rounds * 100, 1) if rounds else 0.0
            ),
            "log": state.get("log", []),
        }
