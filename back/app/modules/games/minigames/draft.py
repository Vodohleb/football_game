import secrets
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError
from app.modules.cards.models import PlayerCard
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.common import card_snapshot, daily_rng
from app.modules.games.models import GameSession
from app.modules.players.models import PlayerCatalog

DRAFT_POSITIONS = ("GK", "CB", "CM", "LW", "ST")


class DraftGame(BaseMiniGame):
    code = "draft"
    modes = ("classic", "daily")
    default_mode = "classic"

    async def _fill_options(
        self, db: AsyncSession, state: dict[str, Any]
    ) -> None:
        position = DRAFT_POSITIONS[state["round"]]
        result = await db.execute(
            select(PlayerCard, PlayerCatalog)
            .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
            .where(
                PlayerCard.is_active.is_(True),
                PlayerCatalog.is_active.is_(True),
                or_(
                    PlayerCatalog.primary_position == position,
                    PlayerCatalog.secondary_positions.contains([position]),
                ),
            )
            .order_by(PlayerCard.id)
        )
        rows = [(card, player) for card, player in result.all()]
        if not rows:
            raise ConflictError(
                "No cards available for this draft position",
                code="GAME_UNAVAILABLE",
            )

        if state["mode"] == "daily":
            rng = daily_rng("draft", position, state["round"])
        else:
            rng = secrets.SystemRandom()

        selected = rng.sample(rows, min(3, len(rows)))
        state["options"] = [
            card_snapshot(card, player) for card, player in selected
        ]

    async def create_initial_state(
        self, db: AsyncSession, user_id: Any, mode: str
    ) -> dict[str, Any]:
        state: dict[str, Any] = {
            "mode": mode,
            "round": 0,
            "total_rounds": len(DRAFT_POSITIONS),
            "positions": list(DRAFT_POSITIONS),
            "picks": [],
            "options": [],
            "score": 0,
            "finished": False,
        }
        await self._fill_options(db, state)
        return state

    async def handle_action(
        self,
        db: AsyncSession,
        session: GameSession,
        action: str,
        payload: dict[str, Any],
    ) -> ActionOutcome:
        if action != "pick":
            raise BadRequestError(
                "Unknown draft action", code="UNKNOWN_ACTION"
            )

        state = dict(session.state)
        card_id = payload.get("card_id")
        if not isinstance(card_id, str):
            raise BadRequestError(
                "card_id is required", code="INVALID_PICK"
            )

        option = next(
            (
                item
                for item in state.get("options", [])
                if item["card_id"] == card_id
            ),
            None,
        )
        if option is None:
            raise BadRequestError(
                "Card is not one of the current options",
                code="INVALID_PICK",
            )

        picks = list(state["picks"])
        picks.append(option)
        state["picks"] = picks
        state["score"] = int(state["score"]) + int(
            option["overall_rating"]
        )
        state["round"] = int(state["round"]) + 1

        if state["round"] >= state["total_rounds"]:
            state["finished"] = True
            state["options"] = []
        else:
            await self._fill_options(db, state)

        return ActionOutcome(
            state=state,
            finished=bool(state["finished"]),
        )

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        return {
            "score": self.final_score(state),
            "picks": state.get("picks", []),
        }
