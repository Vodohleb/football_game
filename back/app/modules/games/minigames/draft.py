import secrets
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError
from app.modules.cards.models import PlayerCard
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.common import card_snapshot, daily_rng
from app.modules.games.models import GameSession
from app.modules.players.models import PlayerCatalog
from app.modules.squads.formations import FORMATIONS

DRAFT_FORMATIONS = tuple(FORMATIONS)
DEFAULT_FORMATION = "4-3-3"
POSITION_MATCH_BONUS = 10
BALANCE_BONUS = 25


def _formation_or_default(formation: str | None) -> str:
    normalized = (formation or DEFAULT_FORMATION).strip().upper()
    if normalized not in FORMATIONS:
        raise BadRequestError(
            "Unknown draft formation",
            code="INVALID_FORMATION",
            details={"formations": list(FORMATIONS)},
        )
    return FORMATIONS[normalized].code


class DraftGame(BaseMiniGame):
    code = "draft"
    modes = ("classic", "daily")
    default_mode = "classic"

    def _picked_ids(
        self, state: dict[str, Any]
    ) -> tuple[list[UUID], list[UUID]]:
        card_ids: list[UUID] = []
        player_ids: list[UUID] = []
        for pick in state.get("picks", []):
            for key, target in (
                ("card_id", card_ids),
                ("player_id", player_ids),
            ):
                try:
                    target.append(UUID(str(pick[key])))
                except (KeyError, TypeError, ValueError):
                    continue
        return card_ids, player_ids

    async def _query_rows(
        self,
        db: AsyncSession,
        position: str | None,
        *,
        exclude_cards: list[UUID],
        exclude_players: list[UUID],
    ) -> list[tuple[PlayerCard, PlayerCatalog]]:
        stmt = (
            select(PlayerCard, PlayerCatalog)
            .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
            .where(
                PlayerCard.is_active.is_(True),
                PlayerCatalog.is_active.is_(True),
            )
        )
        if position is not None:
            stmt = stmt.where(
                or_(
                    func.coalesce(
                        PlayerCard.position, PlayerCatalog.primary_position
                    )
                    == position,
                    (
                        PlayerCard.position.is_(None)
                        & or_(
                            PlayerCatalog.primary_position == position,
                            PlayerCatalog.secondary_positions.contains(
                                [position]
                            ),
                        )
                    ),
                )
            )
        if exclude_cards:
            stmt = stmt.where(PlayerCard.id.notin_(exclude_cards))
        if exclude_players:
            stmt = stmt.where(
                PlayerCatalog.id.notin_(exclude_players)
            )
        result = await db.execute(stmt.order_by(PlayerCard.id))
        return [(card, player) for card, player in result.all()]

    async def _fill_options(
        self, db: AsyncSession, state: dict[str, Any]
    ) -> None:
        round_index = int(state["round"])
        positions = state["positions"]
        position = positions[round_index]
        picked_cards, picked_players = self._picked_ids(state)

        rows = await self._query_rows(
            db,
            position,
            exclude_cards=picked_cards,
            exclude_players=picked_players,
        )
        if not rows:
            rows = await self._query_rows(
                db,
                None,
                exclude_cards=picked_cards,
                exclude_players=picked_players,
            )
        if not rows:
            rows = await self._query_rows(
                db,
                position,
                exclude_cards=[],
                exclude_players=[],
            )
        if not rows:
            rows = await self._query_rows(
                db,
                None,
                exclude_cards=[],
                exclude_players=[],
            )

        if not rows:
            raise ConflictError(
                "No cards available for this draft position",
                code="GAME_UNAVAILABLE",
            )

        unique_rows: list[tuple[PlayerCard, PlayerCatalog]] = []
        seen_players: set[UUID] = set()
        for card, player in rows:
            if player.id in seen_players:
                continue
            seen_players.add(player.id)
            unique_rows.append((card, player))
        rows = unique_rows

        if state["mode"] == "daily":
            rng = daily_rng(
                "draft",
                state["formation"],
                position,
                round_index,
            )
        else:
            rng = secrets.SystemRandom()

        selected = rng.sample(rows, min(3, len(rows)))
        state["options"] = [
            card_snapshot(card, player) for card, player in selected
        ]

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        formation = _formation_or_default(
            (options or {}).get("formation")
        )
        slots = FORMATIONS[formation].slots
        state: dict[str, Any] = {
            "mode": mode,
            "formation": formation,
            "round": 0,
            "total_rounds": len(slots),
            "positions": [slot.position for slot in slots],
            "slot_ids": [slot.slot_id for slot in slots],
            "picks": [],
            "options": [],
            "score": 0,
            "position_matches": 0,
            "balance_bonus": 0,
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
        if state.get("finished"):
            return ActionOutcome(state=state, finished=True)

        round_index = int(state.get("round", 0))
        positions = state.get("positions", [])
        if round_index >= len(positions):
            state["finished"] = True
            state["options"] = []
            return ActionOutcome(state=state, finished=True)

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

        position = state["positions"][round_index]
        slot_id = state["slot_ids"][round_index]

        pick = {
            **option,
            "slot_id": slot_id,
            "slot_position": position,
            "position_match": option["position"] == position,
        }
        picks = list(state["picks"])
        picks.append(pick)
        state["picks"] = picks

        matches = int(state.get("position_matches", 0)) + (
            1 if pick["position_match"] else 0
        )
        state["position_matches"] = matches
        state["score"] = self._calculate_score(state)
        state["round"] = round_index + 1

        if state["round"] >= state["total_rounds"]:
            state["finished"] = True
            state["balance_bonus"] = BALANCE_BONUS
            state["score"] = self._calculate_score(state)
            state["options"] = []
        else:
            await self._fill_options(db, state)

        return ActionOutcome(
            state=state,
            finished=bool(state["finished"]),
        )

    def _calculate_score(self, state: dict[str, Any]) -> int:
        picks = state.get("picks", [])
        total = sum(int(pick["overall_rating"]) for pick in picks)
        matches = int(state.get("position_matches", 0))
        balance = int(state.get("balance_bonus", 0))
        return total + matches * POSITION_MATCH_BONUS + balance

    def final_score(self, state: dict[str, Any]) -> int:
        return int(state.get("score", 0))

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        picks = state.get("picks", [])
        total_rating = sum(
            int(pick["overall_rating"]) for pick in picks
        )
        average = (
            round(total_rating / len(picks), 2) if picks else 0.0
        )
        return {
            "score": self.final_score(state),
            "formation": state.get("formation"),
            "picks": picks,
            "average_ovr": average,
            "position_matches": int(
                state.get("position_matches", 0)
            ),
            "balance_bonus": int(state.get("balance_bonus", 0)),
            "total_rounds": int(state.get("total_rounds", 0)),
        }
