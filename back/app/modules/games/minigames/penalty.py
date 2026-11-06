import secrets
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.models import GameSession

MAX_SHOTS = 5
SECTORS = 9


class PenaltyGame(BaseMiniGame):
    code = "penalty"
    modes = ("normal", "hard")
    default_mode = "normal"

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "mode": mode,
            "shots": 0,
            "max_shots": MAX_SHOTS,
            "goals": 0,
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

        state = dict(session.state)
        if state.get("finished"):
            return ActionOutcome(state=state, finished=True)

        keeper_sector = secrets.randbelow(SECTORS)
        if state["mode"] == "hard" and secrets.randbelow(100) < 55:
            keeper_sector = sector

        goal = sector != keeper_sector
        shots = int(state["shots"]) + 1
        goals = int(state["goals"]) + (1 if goal else 0)
        log = list(state.get("log", []))
        log.append(
            {
                "shot": shots,
                "sector": sector,
                "keeper_sector": keeper_sector,
                "goal": goal,
            }
        )

        state["shots"] = shots
        state["goals"] = goals
        state["log"] = log
        state["score"] = goals * 100

        if shots >= int(state["max_shots"]):
            if goals == MAX_SHOTS:
                state["score"] = goals * 100 + 500
            state["finished"] = True

        return ActionOutcome(
            state=state,
            finished=bool(state["finished"]),
            message="Goal!" if goal else "Saved",
        )

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        return {
            "score": self.final_score(state),
            "goals": state.get("goals", 0),
            "shots": state.get("shots", 0),
            "log": state.get("log", []),
        }
