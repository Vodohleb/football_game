"""Guess the Player — career-based football quiz.

The whole senior career is shown immediately.  The player must identify the
footballer by name; the backend validates the answer, applies a time bonus and
keeps score across Endless rounds.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.modules.catalog.countries import nationality_code
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.common import answers_match, get_player
from app.modules.games.minigames.pool import (
    DIFFICULTY_BASE_SCORE,
    DIFFICULTY_LABEL,
    MAX_ATTEMPTS_BY_DIFFICULTY,
    MAX_TIME_BONUS,
    PoolEntry,
    career_payload,
    current_club,
    current_league,
    load_ambiguity,
    player_difficulty,
    select_entry,
)
from app.modules.games.models import GameSession
from app.utils.time import utcnow

ROUND_TIME_LIMIT_SECONDS = 60
WRONG_ATTEMPT_PENALTY = 10
USER_DIFFICULTY_MULTIPLIER = {"easy": 0.9, "medium": 1.0, "hard": 1.15}
USER_DIFFICULTY_LABEL = {
    "easy": "Лёгкая",
    "medium": "Средняя",
    "hard": "Сложная",
}
DEFAULT_DIFFICULTY = "medium"
SUPPORTED_DIFFICULTIES = ("easy", "medium", "hard")


def _as_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        from datetime import UTC

        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _profile(entry: PoolEntry) -> dict[str, Any]:
    player = entry.player
    return {
        "name": player.full_name,
        "short_name": player.short_name,
        "club": current_club(entry),
        "league": current_league(entry),
        "nationality": player.nationality,
        "nationality_code": nationality_code(player.nationality),
        "position": player.primary_position,
        "photo_url": player.photo_url,
        "photo_source": player.photo_source,
        "is_retired": player.is_retired,
        "career_start_year": player.career_start_year,
        "career_end_year": player.career_end_year,
        "achievements": list(player.achievements or []),
    }


class GuessThePlayerGame(BaseMiniGame):
    code = "guess_player"
    modes = ("classic", "endless", "daily")
    default_mode = "classic"

    async def _new_round(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        *,
        exclude_ids: list[str] | None = None,
        difficulty: str = DEFAULT_DIFFICULTY,
    ) -> tuple[dict[str, Any], PoolEntry]:
        entry = await select_entry(
            db,
            game_code=self.code,
            mode=mode,
            user_id=user_id,
            exclude_ids=exclude_ids or [],
            require_career=True,
        )
        player_level = player_difficulty(entry.player.popularity_level)
        base = round(
            DIFFICULTY_BASE_SCORE[player_level] * USER_DIFFICULTY_MULTIPLIER.get(difficulty, 1.0)
        )
        now = utcnow().isoformat()
        state = {
            "mode": mode,
            "difficulty": difficulty,
            "difficulty_label": USER_DIFFICULTY_LABEL[difficulty],
            "player_difficulty_label": DIFFICULTY_LABEL[player_level],
            "round": 1,
            "player_id": str(entry.player.id),
            "player_name": entry.player.full_name,
            "profile": _profile(entry),
            "career": career_payload(entry),
            "player_difficulty": player_level,
            "base_score": max(10, base),
            "attempts": 0,
            "max_attempts": (
                1 if mode == "endless" else MAX_ATTEMPTS_BY_DIFFICULTY.get(difficulty, 3)
            ),
            "used_player_ids": [str(entry.player.id)],
            "ambiguous_answers": sorted(await load_ambiguity(db)),
            "round_started_at": now,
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
        difficulty = (options or {}).get("difficulty") or DEFAULT_DIFFICULTY
        if difficulty not in SUPPORTED_DIFFICULTIES:
            difficulty = DEFAULT_DIFFICULTY
        if mode == "daily":
            # Every player must face the same Daily parameters so the score is
            # comparable on the daily leaderboard.
            difficulty = "medium"
        state, _ = await self._new_round(db, user_id, mode, difficulty=difficulty)
        return state

    def _time_bonus(self, state: dict[str, Any]) -> int:
        started = _as_datetime(state.get("round_started_at"))
        if started is None:
            return 0
        elapsed = max(0.0, (utcnow() - started).total_seconds())
        remaining = max(0.0, 1.0 - elapsed / ROUND_TIME_LIMIT_SECONDS)
        return int(round(MAX_TIME_BONUS * remaining))

    def _round_score(self, state: dict[str, Any]) -> int:
        base = int(state.get("base_score", 100))
        penalty = int(state.get("attempts", 0)) * WRONG_ATTEMPT_PENALTY
        return max(10, base + self._time_bonus(state) - penalty)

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

        if action != "answer":
            raise BadRequestError(
                "Guess the Player supports only the answer action",
                code="UNKNOWN_ACTION",
            )

        if state.get("awaiting_next"):
            raise BadRequestError(
                "Сначала перейдите к следующему раунду",
                code="NEXT_ROUND_REQUIRED",
            )

        answer = payload.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise BadRequestError("Answer is required", code="INVALID_ANSWER")

        player = await get_player(db, state["player_id"])
        if answers_match(
            answer,
            player,
            ambiguous=set(state.get("ambiguous_answers", [])),
        ):
            points = self._round_score(state)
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
                "time_bonus": self._time_bonus(state),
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
        if state["attempts"] >= int(state.get("max_attempts", 3)):
            state["round_score"] = 0
            state["round_result"] = {
                "correct": False,
                "points": 0,
                "answer": state["player_name"],
                "profile": state["profile"],
                "time_bonus": 0,
            }
            state["finished"] = True
            return ActionOutcome(state=state, finished=True, message="No attempts left")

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
        mode = state.get("mode", "classic")
        difficulty = state.get("difficulty", DEFAULT_DIFFICULTY)
        try:
            entry = await select_entry(
                db,
                game_code=self.code,
                mode=mode,
                user_id=session.user_id,
                exclude_ids=used,
                require_career=True,
            )
        except Exception:
            state["finished"] = True
            return ActionOutcome(state=state, finished=True)

        player_level = player_difficulty(entry.player.popularity_level)
        base = round(
            DIFFICULTY_BASE_SCORE[player_level] * USER_DIFFICULTY_MULTIPLIER.get(difficulty, 1.0)
        )
        used.append(str(entry.player.id))
        state.update(
            {
                "round": int(state.get("round", 1)) + 1,
                "player_id": str(entry.player.id),
                "player_name": entry.player.full_name,
                "profile": _profile(entry),
                "career": career_payload(entry),
                "player_difficulty": player_level,
                "player_difficulty_label": DIFFICULTY_LABEL[player_level],
                "base_score": max(10, base),
                "attempts": 0,
                "max_attempts": int(state.get("max_attempts", 1)),
                "used_player_ids": used,
                "ambiguous_answers": sorted(await load_ambiguity(db)),
                "round_started_at": utcnow().isoformat(),
                "round_score": 0,
                "round_result": None,
                "awaiting_next": False,
            }
        )
        return ActionOutcome(state=state, finished=False, message="Next round")

    def public_state(self, state: dict[str, Any]) -> dict[str, Any]:
        round_open = bool(state.get("awaiting_next") or state.get("finished"))
        data: dict[str, Any] = {
            "mode": state.get("mode", "classic"),
            "difficulty": state.get("difficulty", DEFAULT_DIFFICULTY),
            "difficulty_label": state.get("difficulty_label", "Средний"),
            "round": state.get("round", 1),
            "attempts": state.get("attempts", 0),
            "max_attempts": state.get("max_attempts", 3),
            "player_difficulty": state.get("player_difficulty", "medium"),
            "player_difficulty_label": state.get("player_difficulty_label", "Средний"),
            "base_score": state.get("base_score", 100),
            "potential_score": int(state.get("base_score", 100)) + MAX_TIME_BONUS,
            "career": state.get("career", []),
            "nationality": state.get("profile", {}).get("nationality"),
            "nationality_code": state.get("profile", {}).get("nationality_code"),
            "position": state.get("profile", {}).get("position"),
            "photo_url": state.get("profile", {}).get("photo_url"),
            "is_retired": state.get("profile", {}).get("is_retired", False),
            "career_start_year": state.get("profile", {}).get("career_start_year"),
            "career_end_year": state.get("profile", {}).get("career_end_year"),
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
            "career": state.get("career", []),
            "round": state.get("round", 1),
            "rounds": state.get("round", 1),
            "score": self.final_score(state),
            "round_score": state.get("round_score", 0),
            "correct_count": state.get("correct_count", 0),
            "wrong_count": state.get("wrong_count", 0),
            "best_streak": state.get("best_streak", 0),
            "attempts": state.get("attempts", 0),
            "max_attempts": state.get("max_attempts", 3),
            "player_difficulty": state.get("player_difficulty", "medium"),
            "difficulty": state.get("difficulty", DEFAULT_DIFFICULTY),
        }
