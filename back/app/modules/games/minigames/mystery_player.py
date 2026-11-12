"""Mystery Player — four sequential clues, no imagery.

The round reveals exactly four clues in a fixed order: nationality, league,
position and club.  Every clue belongs to the same player.  The user can answer
after any clue; a wrong answer requires the next clue before another attempt.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.modules.catalog.countries import nationality_code
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.common import answers_match, get_player
from app.modules.games.minigames.pool import (
    PoolEntry,
    current_club,
    current_league,
    load_ambiguity,
    select_entry,
)
from app.modules.games.models import GameSession

HINT_ORDER = (
    ("nationality", "Национальность"),
    ("league", "Лига"),
    ("position", "Позиция"),
    ("club", "Клуб"),
)
HINT_REWARDS = {1: 400, 2: 300, 3: 200, 4: 100}
MAX_ATTEMPTS = 4


def _profile(entry: PoolEntry) -> dict[str, Any]:
    player = entry.player
    return {
        "name": player.full_name,
        "short_name": player.short_name,
        "club": current_club(entry),
        "club_short_name": current_club(entry),
        "league": current_league(entry),
        "league_short_name": current_league(entry),
        "nationality": player.nationality,
        "nationality_code": nationality_code(player.nationality),
        "position": player.primary_position,
        "photo_url": player.photo_url,
        "photo_source": player.photo_source,
        "is_retired": player.is_retired,
        "career_start_year": player.career_start_year,
        "career_end_year": player.career_end_year,
    }


def _build_hints(profile: dict[str, Any]) -> list[dict[str, Any]]:
    values = {
        "nationality": {
            "value": profile.get("nationality") or "Не указана",
            "nationality_code": profile.get("nationality_code"),
        },
        "league": {
            "value": profile.get("league") or "Не указана",
            "short_name": profile.get("league_short_name"),
        },
        "position": {"value": profile.get("position") or "Не указана"},
        "club": {
            "value": profile.get("club") or "Не указан",
            "short_name": profile.get("club_short_name"),
        },
    }
    return [
        {
            "key": key,
            "label": label,
            **values[key],
            "revealed": index == 0,
        }
        for index, (key, label) in enumerate(HINT_ORDER)
    ]


class MysteryPlayerGame(BaseMiniGame):
    code = "mystery_player"
    modes = ("classic", "endless", "daily")
    default_mode = "classic"

    async def _new_round(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        *,
        exclude_ids: list[str] | None = None,
        hint_rewards: dict[int, int] | None = None,
    ) -> tuple[dict[str, Any], PoolEntry]:
        entry = await select_entry(
            db,
            game_code=self.code,
            mode=mode,
            user_id=user_id,
            exclude_ids=exclude_ids or [],
        )
        profile = _profile(entry)
        state = {
            "mode": mode,
            "round": 1,
            "player_id": str(entry.player.id),
            "player_name": entry.player.full_name,
            "profile": profile,
            "hints": _build_hints(profile),
            "hints_revealed": 1,
            "hint_rewards": hint_rewards or HINT_REWARDS,
            "ambiguous_answers": sorted(await load_ambiguity(db)),
            "attempts": 0,
            "max_attempts": MAX_ATTEMPTS,
            "can_answer": True,
            "used_player_ids": [str(entry.player.id)],
            "score": 0,
            "round_score": 0,
            "streak": 0,
            "best_streak": 0,
            "correct_count": 0,
            "wrong_count": 0,
            "round_result": None,
            "awaiting_next": False,
            "finished": False,
        }
        return state, entry

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raw_rewards = (options or {}).get("hint_rewards")
        hint_rewards = HINT_REWARDS
        if isinstance(raw_rewards, dict):
            parsed: dict[int, int] = {}
            for key, value in raw_rewards.items():
                try:
                    parsed[int(key)] = int(value)
                except (TypeError, ValueError):
                    continue
            if len(parsed) == len(HINT_ORDER):
                hint_rewards = parsed
        state, _ = await self._new_round(
            db, user_id, mode, hint_rewards=hint_rewards
        )
        return state

    async def handle_action(
        self,
        db: AsyncSession,
        session: GameSession,
        action: str,
        payload: dict[str, Any],
    ) -> ActionOutcome:
        state = dict(session.state or {})
        if state.get("finished"):
            return ActionOutcome(state=state, finished=True)

        if action == "next_round":
            if not state.get("awaiting_next"):
                raise BadRequestError(
                    "Следующий раунд ещё недоступен",
                    code="ROUND_NOT_FINISHED",
                )
            return await self._advance_round(db, session, state)

        if action == "reveal_hint":
            revealed = int(state.get("hints_revealed", 1))
            if revealed < len(HINT_ORDER):
                state["hints_revealed"] = revealed + 1
                for index, hint in enumerate(state["hints"]):
                    hint["revealed"] = index < revealed + 1
                state["can_answer"] = True
            return ActionOutcome(state=state, finished=False, message="Hint revealed")

        if action != "answer":
            raise BadRequestError(
                "Mystery Player supports hint and answer actions",
                code="UNKNOWN_ACTION",
            )

        if state.get("awaiting_next"):
            raise BadRequestError(
                "Сначала перейдите к следующему раунду",
                code="NEXT_ROUND_REQUIRED",
            )
        if not state.get("can_answer", True):
            raise BadRequestError(
                "Откройте следующую подсказку, чтобы попробовать снова",
                code="NEXT_HINT_REQUIRED",
            )

        answer = payload.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise BadRequestError("Answer is required", code="INVALID_ANSWER")

        player = await get_player(db, state["player_id"])
        revealed = int(state.get("hints_revealed", 1))
        if answers_match(
            answer,
            player,
            ambiguous=set(state.get("ambiguous_answers", [])),
        ):
            rewards = state.get("hint_rewards", HINT_REWARDS)
            points = int(rewards.get(revealed, rewards.get(str(revealed), 100)))
            state["round_score"] = points
            state["score"] = int(state.get("score", 0)) + points
            state["correct_count"] = int(state.get("correct_count", 0)) + 1
            state["streak"] = int(state.get("streak", 0)) + 1
            state["best_streak"] = max(int(state.get("best_streak", 0)), int(state["streak"]))
            state["round_result"] = {
                "correct": True,
                "points": points,
                "answer": state["player_name"],
                "profile": state["profile"],
                "hints_revealed": revealed,
            }
            if state.get("mode") == "endless":
                state["awaiting_next"] = True
                return ActionOutcome(
                    state=state,
                    finished=False,
                    message="Correct answer",
                )
            state["finished"] = True
            return ActionOutcome(state=state, finished=True, message="Correct answer")

        state["attempts"] = int(state.get("attempts", 0)) + 1
        state["wrong_count"] = int(state.get("wrong_count", 0)) + 1
        state["streak"] = 0
        if revealed >= len(HINT_ORDER) or state["attempts"] >= int(
            state.get("max_attempts", MAX_ATTEMPTS)
        ):
            state["round_score"] = 0
            state["round_result"] = {
                "correct": False,
                "points": 0,
                "answer": state["player_name"],
                "profile": state["profile"],
                "hints_revealed": revealed,
            }
            state["finished"] = True
            return ActionOutcome(state=state, finished=True, message="No attempts left")

        state["can_answer"] = False
        return ActionOutcome(state=state, finished=False, message="Wrong answer")

    async def _advance_round(
        self,
        db: AsyncSession,
        session: GameSession,
        state: dict[str, Any],
    ) -> ActionOutcome:
        used = list(state.get("used_player_ids", []))
        current_id = str(state.get("player_id"))
        if current_id and current_id not in used:
            used.append(current_id)
        try:
            entry = await select_entry(
                db,
                game_code=self.code,
                mode=state.get("mode", "classic"),
                user_id=session.user_id,
                exclude_ids=used,
            )
        except Exception:
            state["finished"] = True
            return ActionOutcome(state=state, finished=True)

        profile = _profile(entry)
        used.append(str(entry.player.id))
        state.update(
            {
                "round": int(state.get("round", 1)) + 1,
                "player_id": str(entry.player.id),
                "player_name": entry.player.full_name,
                "profile": profile,
                "hints": _build_hints(profile),
                "hints_revealed": 1,
                "ambiguous_answers": sorted(await load_ambiguity(db)),
                "attempts": 0,
                "can_answer": True,
                "used_player_ids": used,
                "round_score": 0,
                "round_result": None,
                "awaiting_next": False,
            }
        )
        return ActionOutcome(state=state, finished=False, message="Next round")

    def public_state(self, state: dict[str, Any]) -> dict[str, Any]:
        revealed = int(state.get("hints_revealed", 1))
        hints = []
        for index, hint in enumerate(state.get("hints", [])):
            visible = index < revealed
            item = {
                "key": hint.get("key"),
                "label": hint.get("label"),
                "revealed": visible,
            }
            if visible:
                item["value"] = hint.get("value")
                item["nationality_code"] = hint.get("nationality_code")
                item["short_name"] = hint.get("short_name")
            hints.append(item)
        round_open = bool(state.get("awaiting_next") or state.get("finished"))
        profile = state.get("profile", {})
        rewards = state.get("hint_rewards", HINT_REWARDS)
        reward_values = [
            int(
                rewards.get(
                    str(index),
                    rewards.get(index, HINT_REWARDS.get(index, 0)),
                )
            )
            for index in range(1, len(HINT_ORDER) + 1)
        ]
        data: dict[str, Any] = {
            "mode": state.get("mode", "classic"),
            "round": state.get("round", 1),
            "photo_url": profile.get("photo_url"),
            "is_retired": profile.get("is_retired", False),
            "hint_rewards": reward_values,
            "hints": hints,
            "hints_total": len(HINT_ORDER),
            "hints_revealed": revealed,
            "hints_remaining": max(0, len(HINT_ORDER) - revealed),
            "potential_score": int(
                state.get("hint_rewards", {}).get(
                    str(revealed),
                    state.get("hint_rewards", {}).get(revealed, HINT_REWARDS.get(revealed, 100)),
                )
            ),
            "attempts": state.get("attempts", 0),
            "max_attempts": state.get("max_attempts", MAX_ATTEMPTS),
            "can_answer": state.get("can_answer", True),
            "score": state.get("score", 0),
            "round_score": state.get("round_score", 0),
            "streak": state.get("streak", 0),
            "best_streak": state.get("best_streak", 0),
            "correct_count": state.get("correct_count", 0),
            "wrong_count": state.get("wrong_count", 0),
            "used_count": len(state.get("used_player_ids", [])),
            "awaiting_next": state.get("awaiting_next", False),
            "round_result": state.get("round_result"),
            "finished": state.get("finished", False),
        }
        if round_open:
            data["answer"] = state.get("player_name")
            data["player"] = state.get("profile")
            data["player_id"] = state.get("player_id")
        return data

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        return {
            "answer": state.get("player_name"),
            "correct": bool(state.get("round_result", {}).get("correct")),
            "player": state.get("profile"),
            "round": state.get("round", 1),
            "rounds": state.get("round", 1),
            "score": self.final_score(state),
            "round_score": state.get("round_score", 0),
            "hints_revealed": state.get("hints_revealed", 1),
            "correct_count": state.get("correct_count", 0),
            "wrong_count": state.get("wrong_count", 0),
            "best_streak": state.get("best_streak", 0),
            "attempts": state.get("attempts", 0),
        }
