from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.common import get_player, pick_players
from app.modules.games.models import GameSession

MAX_MISTAKES = 3
CELLS = 9
POINTS_PER_CELL = 20
LINES: tuple[tuple[int, int, int], ...] = (
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
)


class TikiTakaToeGame(BaseMiniGame):
    code = "tiki_taka_toe"
    modes = ("classic", "daily")
    default_mode = "classic"

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        players = await pick_players(db, CELLS, mode, self.code)
        if not players:
            raise ConflictError(
                "No players available for this game",
                code="GAME_UNAVAILABLE",
            )

        cells = [
            {
                "cell_id": index,
                "position": player.primary_position,
                "nationality": player.nationality,
            }
            for index, player in enumerate(players)
        ]
        return {
            "mode": mode,
            "cells": cells,
            "filled": {},
            "used_player_ids": [],
            "score": 0,
            "mistakes": 0,
            "max_mistakes": MAX_MISTAKES,
            "completed_lines": 0,
            "lines": [],
            "finished": False,
        }

    def _register_mistake(
        self, state: dict[str, Any], message: str
    ) -> ActionOutcome:
        state["mistakes"] = int(state["mistakes"]) + 1
        if state["mistakes"] >= int(state["max_mistakes"]):
            state["finished"] = True
        return ActionOutcome(
            state=state,
            finished=bool(state["finished"]),
            message=message,
        )

    async def handle_action(
        self,
        db: AsyncSession,
        session: GameSession,
        action: str,
        payload: dict[str, Any],
    ) -> ActionOutcome:
        if action != "place":
            raise BadRequestError(
                "Unknown tiki-taka-toe action", code="UNKNOWN_ACTION"
            )

        state = dict(session.state)
        if state.get("finished"):
            return ActionOutcome(state=state, finished=True)

        cell_id = payload.get("cell_id")
        if (
            isinstance(cell_id, bool)
            or not isinstance(cell_id, int)
            or cell_id < 0
            or cell_id >= len(state["cells"])
        ):
            raise BadRequestError(
                "Invalid cell id", code="INVALID_CELL"
            )
        if str(cell_id) in state["filled"]:
            raise BadRequestError(
                "Cell is already filled", code="CELL_FILLED"
            )

        player_id = payload.get("player_id")
        if not isinstance(player_id, str):
            raise BadRequestError(
                "player_id is required", code="INVALID_PLAYER"
            )
        player = await get_player(db, player_id)

        used = set(state.get("used_player_ids", []))
        if str(player.id) in used:
            return self._register_mistake(
                state, "Player is already used"
            )

        cell = state["cells"][cell_id]
        position_matches = (
            player.primary_position == cell["position"]
            or cell["position"] in player.secondary_positions
        )
        if not position_matches or player.nationality != cell["nationality"]:
            return self._register_mistake(
                state, "Player does not match the cell condition"
            )

        filled = dict(state["filled"])
        filled[str(cell_id)] = {
            "player_id": str(player.id),
            "player_name": player.short_name,
            "player_full_name": player.full_name,
        }
        used.add(str(player.id))

        state["filled"] = filled
        state["used_player_ids"] = sorted(used)
        state["score"] = int(state["score"]) + POINTS_PER_CELL
        completed_lines = [
            list(line)
            for line in LINES
            if all(str(index) in filled for index in line)
        ]
        state["lines"] = completed_lines
        state["completed_lines"] = len(completed_lines)
        if len(filled) >= len(state["cells"]):
            state["finished"] = True

        return ActionOutcome(
            state=state,
            finished=bool(state["finished"]),
            message="Correct player",
        )

    def public_state(self, state: dict[str, Any]) -> dict[str, Any]:
        return {
            "mode": state.get("mode"),
            "cells": state.get("cells", []),
            "filled": state.get("filled", {}),
            "score": state.get("score", 0),
            "mistakes": state.get("mistakes", 0),
            "max_mistakes": state.get("max_mistakes", MAX_MISTAKES),
            "completed_lines": state.get("completed_lines", 0),
            "lines": state.get("lines", []),
            "finished": state.get("finished", False),
        }

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        return {
            "score": self.final_score(state),
            "filled": state.get("filled", {}),
            "mistakes": state.get("mistakes", 0),
            "completed_lines": state.get("completed_lines", 0),
            "lines": state.get("lines", []),
        }
