from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.modules.games.models import GameSession


@dataclass(slots=True)
class ActionOutcome:
    state: dict[str, Any]
    finished: bool = False
    message: str | None = None


class BaseMiniGame:
    code: str = ""
    modes: tuple[str, ...] = ("classic",)
    default_mode: str = "classic"

    def normalize_mode(self, mode: str | None) -> str:
        normalized = (mode or self.default_mode).strip().lower()
        if normalized not in self.modes:
            raise BadRequestError(
                "Unsupported game mode", code="INVALID_MODE"
            )
        return normalized

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError

    async def handle_action(
        self,
        db: AsyncSession,
        session: GameSession,
        action: str,
        payload: dict[str, Any],
    ) -> ActionOutcome:
        raise NotImplementedError

    def public_state(self, state: dict[str, Any]) -> dict[str, Any]:
        return dict(state)

    def final_score(self, state: dict[str, Any]) -> int:
        return int(state.get("score", 0))

    def reward_multiplier(
        self, state: dict[str, Any], *, daily_completed: int
    ) -> tuple[float, float]:
        """Return (coins, xp) multipliers for the completed run.

        The default is neutral. Games with difficulty, challenge conditions or
        anti-farm rules override this hook.
        """

        return 1.0, 1.0

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        return {"score": self.final_score(state)}
