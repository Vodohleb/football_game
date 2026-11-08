import secrets
from collections import Counter
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.games.minigames.base import ActionOutcome, BaseMiniGame
from app.modules.games.minigames.common import card_snapshot, daily_rng
from app.modules.games.minigames.draft_config import (
    CAPTAIN_BONUS_ORDER,
    CAPTAIN_BONUSES,
    CHALLENGES,
    CHEMISTRY_CONFIG,
    DEFAULT_CHALLENGE,
    DEFAULT_DIFFICULTY,
    DIFFICULTIES,
    DRAFT_MODES,
    RATING_WEIGHTS,
    REWARD_CONFIG,
    challenge_or_default,
    evaluate_challenge,
)
from app.modules.games.models import GameSession
from app.modules.players.models import PlayerCatalog
from app.modules.squads.formations import FORMATIONS

DRAFT_FORMATIONS = tuple(FORMATIONS)
DEFAULT_FORMATION = "4-3-3"
MAX_SCORE = 1000
CAPTAIN_OPTIONS_COUNT = 3
CAPTAIN_POOL_SIZE = 60

DEFENDERS = {"LB", "CB", "RB", "LWB", "RWB"}
MIDFIELDERS = {"CDM", "CM", "CAM", "LM", "RM"}
ATTACKERS = {"LW", "RW", "ST", "CF"}

LINE_BY_POSITION: dict[str, str] = {
    "GK": "goalkeeper",
    "LB": "defense",
    "CB": "defense",
    "RB": "defense",
    "LWB": "defense",
    "RWB": "defense",
    "CDM": "midfield",
    "CM": "midfield",
    "CAM": "midfield",
    "LM": "midfield",
    "RM": "midfield",
    "LW": "attack",
    "RW": "attack",
    "ST": "attack",
    "CF": "attack",
}


def _formation_or_default(formation: str | None) -> str:
    normalized = (formation or DEFAULT_FORMATION).strip().upper()
    if normalized not in FORMATIONS:
        raise BadRequestError(
            "Unknown draft formation",
            code="INVALID_FORMATION",
            details={"formations": list(FORMATIONS)},
        )
    return FORMATIONS[normalized].code


def _difficulty_or_default(difficulty: str | None) -> str:
    normalized = (difficulty or DEFAULT_DIFFICULTY).strip().lower()
    if normalized not in DIFFICULTIES:
        raise BadRequestError(
            "Unknown draft difficulty",
            code="INVALID_DIFFICULTY",
            details={"difficulties": list(DIFFICULTIES)},
        )
    return normalized


def _position_group(position: str) -> str:
    if position == "GK":
        return "gk"
    if position in DEFENDERS:
        return "def"
    if position in MIDFIELDERS:
        return "mid"
    if position in ATTACKERS:
        return "atk"
    return "mid"


def _line_for_position(position: str) -> str:
    return LINE_BY_POSITION.get(position, "midfield")


def _position_points(slot_position: str, card_position: str) -> float:
    if slot_position == card_position:
        return float(CHEMISTRY_CONFIG["position_exact"])
    if _position_group(slot_position) == _position_group(card_position):
        return float(CHEMISTRY_CONFIG["position_compatible"])
    return 0.0


def _clamp(value: int) -> int:
    return max(0, min(100, int(value)))


def _link_strength(pick_a: dict[str, Any], pick_b: dict[str, Any]) -> int:
    strength = 0
    if pick_a.get("nationality") == pick_b.get("nationality"):
        strength += 30
    if pick_a.get("club") == pick_b.get("club"):
        strength += 55
    if pick_a.get("league") == pick_b.get("league"):
        strength += 15
    return min(100, strength)


def _link_color(strength: int) -> str:
    if strength >= 60:
        return "green"
    if strength >= 30:
        return "yellow"
    return "red"


class DraftGame(BaseMiniGame):
    code = "draft"
    modes = DRAFT_MODES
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
        user_id: UUID | None = None,
        owned_only: bool = False,
        challenge: Any = None,
        order_by_rating: bool = False,
    ) -> list[tuple[PlayerCard, PlayerCatalog]]:
        stmt = (
            select(PlayerCard, PlayerCatalog)
            .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
            .where(
                PlayerCard.is_active.is_(True),
                PlayerCatalog.is_active.is_(True),
            )
        )
        if owned_only:
            if user_id is None:
                raise ConflictError(
                    "Club Draft requires an authenticated player",
                    code="GAME_UNAVAILABLE",
                )
            stmt = stmt.join(
                UserCard, UserCard.card_id == PlayerCard.id
            ).where(
                UserCard.user_id == user_id,
                UserCard.is_active.is_(True),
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
        if challenge is not None:
            if challenge.rule == "league_only":
                stmt = stmt.where(
                    func.coalesce(
                        PlayerCard.league_name, PlayerCatalog.league
                    )
                    == challenge.target
                )
            elif challenge.rule == "max_rating":
                stmt = stmt.where(
                    PlayerCard.overall_rating <= int(challenge.target)
                )
        if exclude_cards:
            stmt = stmt.where(PlayerCard.id.notin_(exclude_cards))
        if exclude_players:
            stmt = stmt.where(
                PlayerCatalog.id.notin_(exclude_players)
            )
        if order_by_rating:
            stmt = stmt.order_by(
                PlayerCard.overall_rating.desc(),
                PlayerCard.id,
            )
        else:
            stmt = stmt.order_by(PlayerCard.id)
        result = await db.execute(stmt)
        return [(card, player) for card, player in result.all()]

    @staticmethod
    def _dedupe_rows(
        rows: list[tuple[PlayerCard, PlayerCatalog]]
    ) -> list[tuple[PlayerCard, PlayerCatalog]]:
        unique: list[tuple[PlayerCard, PlayerCatalog]] = []
        seen_players: set[UUID] = set()
        for card, player in rows:
            if player.id in seen_players:
                continue
            seen_players.add(player.id)
            unique.append((card, player))
        return unique

    async def _rows_for_state(
        self,
        db: AsyncSession,
        state: dict[str, Any],
        user_id: UUID,
        *,
        position: str | None,
        exclude_cards: list[UUID],
        exclude_players: list[UUID],
        order_by_rating: bool = False,
    ) -> list[tuple[PlayerCard, PlayerCatalog]]:
        challenge = (
            challenge_or_default(state.get("challenge"))
            if state.get("challenge")
            else None
        )
        owned_only = state.get("mode") == "club"
        return await self._query_rows(
            db,
            position,
            exclude_cards=exclude_cards,
            exclude_players=exclude_players,
            user_id=user_id,
            owned_only=owned_only,
            challenge=challenge,
            order_by_rating=order_by_rating,
        )

    async def _fill_options(
        self,
        db: AsyncSession,
        state: dict[str, Any],
        user_id: UUID,
    ) -> None:
        round_index = int(state["round"])
        positions = state["positions"]
        position = positions[round_index]
        picked_cards, picked_players = self._picked_ids(state)

        rows = await self._rows_for_state(
            db,
            state,
            user_id,
            position=position,
            exclude_cards=picked_cards,
            exclude_players=picked_players,
        )
        if not rows:
            rows = await self._rows_for_state(
                db,
                state,
                user_id,
                position=None,
                exclude_cards=picked_cards,
                exclude_players=picked_players,
            )
        if not rows and state.get("mode") == "club":
            raise ConflictError(
                "Not enough unique cards in your collection",
                code="GAME_UNAVAILABLE",
            )
        if not rows:
            rows = await self._rows_for_state(
                db,
                state,
                user_id,
                position=position,
                exclude_cards=[],
                exclude_players=[],
            )
        if not rows:
            rows = await self._rows_for_state(
                db,
                state,
                user_id,
                position=None,
                exclude_cards=[],
                exclude_players=[],
            )

        if not rows:
            if state.get("mode") == "club":
                raise ConflictError(
                    "Club Draft needs active cards in your collection",
                    code="GAME_UNAVAILABLE",
                )
            raise ConflictError(
                "No cards available for this draft position",
                code="GAME_UNAVAILABLE",
            )

        rows = self._dedupe_rows(rows)

        if state["mode"] == "daily":
            rng = daily_rng(
                "draft",
                state["formation"],
                state.get("difficulty", DEFAULT_DIFFICULTY),
                state.get("challenge") or "none",
                position,
                round_index,
            )
        else:
            rng = secrets.SystemRandom()

        selected = rng.sample(rows, min(3, len(rows)))
        state["options"] = [
            card_snapshot(card, player) for card, player in selected
        ]

    async def _fill_captains(
        self,
        db: AsyncSession,
        state: dict[str, Any],
        user_id: UUID,
    ) -> None:
        rows = await self._rows_for_state(
            db,
            state,
            user_id,
            position=None,
            exclude_cards=[],
            exclude_players=[],
            order_by_rating=True,
        )
        rows = self._dedupe_rows(rows)
        if not rows:
            if state.get("mode") == "club":
                raise ConflictError(
                    "Club Draft needs active cards in your collection",
                    code="GAME_UNAVAILABLE",
                )
            raise ConflictError(
                "No cards available for this draft",
                code="GAME_UNAVAILABLE",
            )

        pool = rows[:CAPTAIN_POOL_SIZE]
        if state["mode"] == "daily":
            rng = daily_rng(
                "draft",
                "captains",
                state["formation"],
                state.get("difficulty", DEFAULT_DIFFICULTY),
                state.get("challenge") or "none",
            )
        else:
            rng = secrets.SystemRandom()

        selected = rng.sample(pool, min(CAPTAIN_OPTIONS_COUNT, len(pool)))
        bonuses = list(CAPTAIN_BONUS_ORDER)
        rng.shuffle(bonuses)
        options: list[dict[str, Any]] = []
        for index, (card, player) in enumerate(selected):
            bonus_code = bonuses[index % len(bonuses)]
            bonus = CAPTAIN_BONUSES[bonus_code]
            snapshot = card_snapshot(card, player)
            snapshot["captain_bonus"] = bonus_code
            snapshot["captain_bonus_label"] = bonus["label"]
            snapshot["captain_bonus_description"] = bonus["description"]
            options.append(snapshot)

        state["captain_options"] = options
        state["captain"] = options[0] if options else None
        state["captain_confirmed"] = False

    async def create_initial_state(
        self,
        db: AsyncSession,
        user_id: Any,
        mode: str,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        options = options or {}
        formation = _formation_or_default(options.get("formation"))
        difficulty = _difficulty_or_default(options.get("difficulty"))
        challenge = None
        if mode == "challenge":
            challenge_code = (
                options.get("challenge") or DEFAULT_CHALLENGE
            ).strip().lower()
            if challenge_code not in CHALLENGES:
                raise BadRequestError(
                    "Unknown draft challenge",
                    code="INVALID_CHALLENGE",
                    details={"challenges": list(CHALLENGES)},
                )
            challenge = CHALLENGES[challenge_code]
        slots = FORMATIONS[formation].slots
        state: dict[str, Any] = {
            "mode": mode,
            "formation": formation,
            "difficulty": difficulty,
            "difficulty_label": DIFFICULTIES[difficulty]["label"],
            "challenge": challenge.code if challenge else None,
            "challenge_title": challenge.title if challenge else None,
            "challenge_description": challenge.description if challenge else None,
            "round": 0,
            "total_rounds": len(slots),
            "positions": [slot.position for slot in slots],
            "slot_ids": [slot.slot_id for slot in slots],
            "picks": [],
            "options": [],
            "captain_options": [],
            "captain": None,
            "captain_confirmed": False,
            "chemistry": 0,
            "chemistry_links": [],
            "line_ratings": {
                "attack": 0,
                "midfield": 0,
                "defense": 0,
                "goalkeeper": 0,
            },
            "average_ovr": 0.0,
            "overall_rating": 0,
            "position_matches": 0,
            "conditions": [],
            "conditions_passed": False,
            "score": 0,
            "finished": False,
        }
        await self._fill_captains(db, state, user_id)
        await self._fill_options(db, state, user_id)
        return state

    def _apply_progress(self, state: dict[str, Any]) -> None:
        picks: list[dict[str, Any]] = list(state.get("picks", []))
        if not picks:
            state["chemistry"] = 0
            state["chemistry_links"] = []
            state["line_ratings"] = {
                "attack": 0,
                "midfield": 0,
                "defense": 0,
                "goalkeeper": 0,
            }
            state["average_ovr"] = 0.0
            state["overall_rating"] = 0
            state["score"] = 0
            state["position_matches"] = 0
            state["conditions"] = []
            state["conditions_passed"] = False
            return

        nation_counts = Counter(
            str(pick.get("nationality") or "") for pick in picks
        )
        club_counts = Counter(
            str(pick.get("club") or "") for pick in picks
        )
        league_counts = Counter(
            str(pick.get("league") or "") for pick in picks
        )
        captain = state.get("captain") or {}
        captain_bonus = captain.get("captain_bonus")

        raw = 0.0
        position_matches = 0
        for pick in picks:
            slot_position = str(pick.get("slot_position") or "")
            card_position = str(pick.get("position") or "")
            exact = slot_position == card_position
            position_matches += 1 if exact else 0
            raw += _position_points(slot_position, card_position)
            raw += min(
                max(nation_counts[str(pick.get("nationality") or "")] - 1, 0),
                int(CHEMISTRY_CONFIG["nation_cap"]),
            ) * float(CHEMISTRY_CONFIG["same_nationality"])
            raw += min(
                max(club_counts[str(pick.get("club") or "")] - 1, 0),
                int(CHEMISTRY_CONFIG["club_cap"]),
            ) * float(CHEMISTRY_CONFIG["same_club"])
            raw += min(
                max(league_counts[str(pick.get("league") or "")] - 1, 0),
                int(CHEMISTRY_CONFIG["league_cap"]),
            ) * float(CHEMISTRY_CONFIG["same_league"])

        if captain_bonus == "nation":
            raw += (
                sum(
                    1
                    for pick in picks
                    if pick.get("nationality")
                    == captain.get("nationality")
                )
                * float(CHEMISTRY_CONFIG["captain_nation"])
            )
        elif captain_bonus == "league":
            raw += (
                sum(
                    1
                    for pick in picks
                    if pick.get("league") == captain.get("league")
                )
                * float(CHEMISTRY_CONFIG["captain_league"])
            )
        elif captain_bonus == "club":
            raw += (
                sum(
                    1
                    for pick in picks
                    if pick.get("club") == captain.get("club")
                )
                * float(CHEMISTRY_CONFIG["captain_club"])
            )

        max_raw = 11 * float(CHEMISTRY_CONFIG["max_raw_per_player"])
        chemistry = _clamp(
            round(
                float(CHEMISTRY_CONFIG["base"])
                + (raw / max_raw) * float(CHEMISTRY_CONFIG["scale"])
            )
        )

        links: list[dict[str, Any]] = []
        for first in range(len(picks)):
            for second in range(first + 1, len(picks)):
                strength = _link_strength(picks[first], picks[second])
                if strength <= 0:
                    continue
                links.append(
                    {
                        "from_index": first,
                        "to_index": second,
                        "from_slot": picks[first].get("slot_id"),
                        "to_slot": picks[second].get("slot_id"),
                        "strength": strength,
                        "color": _link_color(strength),
                    }
                )

        line_values: dict[str, list[int]] = {
            "attack": [],
            "midfield": [],
            "defense": [],
            "goalkeeper": [],
        }
        for pick in picks:
            line = _line_for_position(str(pick.get("slot_position") or ""))
            line_values[line].append(int(pick["overall_rating"]))
        line_ratings = {
            line: (round(sum(values) / len(values)) if values else 0)
            for line, values in line_values.items()
        }
        if captain_bonus == "attack":
            line_ratings["attack"] = _clamp(line_ratings["attack"] + 3)
        elif captain_bonus == "defense":
            line_ratings["defense"] = _clamp(line_ratings["defense"] + 3)

        average_ovr = round(
            sum(int(pick["overall_rating"]) for pick in picks) / len(picks),
            2,
        )
        filled_lines = [value for value in line_ratings.values() if value > 0]
        balance = (
            _clamp(100 - (max(filled_lines) - min(filled_lines)) * 2)
            if filled_lines
            else 0
        )
        position_rate = round(position_matches / len(picks) * 100)
        overall = _clamp(
            round(
                average_ovr * float(RATING_WEIGHTS["average_ovr"])
                + chemistry * float(RATING_WEIGHTS["chemistry"])
                + balance * float(RATING_WEIGHTS["balance"])
                + position_rate * float(RATING_WEIGHTS["position"])
            )
        )

        state["position_matches"] = position_matches
        state["chemistry"] = chemistry
        state["chemistry_links"] = links
        state["line_ratings"] = line_ratings
        state["average_ovr"] = average_ovr
        state["overall_rating"] = overall
        state["score"] = min(MAX_SCORE, overall * 10)

        if state.get("challenge"):
            checklist = evaluate_challenge(
                challenge_or_default(state["challenge"]),
                picks,
                chemistry,
            )
            state["conditions"] = checklist
            state["conditions_passed"] = all(
                condition["passed"] for condition in checklist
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

        if action == "choose_captain":
            if state.get("picks"):
                raise BadRequestError(
                    "Captain cannot be changed after the first pick",
                    code="CAPTAIN_LOCKED",
                )
            card_id = payload.get("card_id")
            option = next(
                (
                    item
                    for item in state.get("captain_options", [])
                    if item.get("card_id") == card_id
                ),
                None,
            )
            if option is None:
                raise BadRequestError(
                    "Unknown captain option", code="INVALID_CAPTAIN"
                )
            state["captain"] = option
            state["captain_confirmed"] = True
            self._apply_progress(state)
            return ActionOutcome(state=state, finished=False)

        if action != "pick":
            raise BadRequestError(
                "Unknown draft action", code="UNKNOWN_ACTION"
            )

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

        # The default captain is already selected, so old clients and quick
        # starts can pick immediately. The new UI confirms explicitly.
        state["captain_confirmed"] = True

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
        state["round"] = round_index + 1

        if state["round"] >= state["total_rounds"]:
            state["finished"] = True
            state["options"] = []
        else:
            await self._fill_options(db, state, session.user_id)

        self._apply_progress(state)
        return ActionOutcome(
            state=state,
            finished=bool(state["finished"]),
        )

    def final_score(self, state: dict[str, Any]) -> int:
        return int(state.get("score", 0))

    def reward_multiplier(
        self, state: dict[str, Any], *, daily_completed: int
    ) -> tuple[float, float]:
        difficulty = state.get("difficulty", DEFAULT_DIFFICULTY)
        coins_mult = float(
            DIFFICULTIES.get(difficulty, DIFFICULTIES[DEFAULT_DIFFICULTY])[
                "reward_multiplier"
            ]
        )
        xp_mult = coins_mult
        mode = state.get("mode", "classic")

        if mode == "challenge":
            multiplier = (
                float(REWARD_CONFIG["challenge_bonus"])
                if state.get("conditions_passed")
                else float(REWARD_CONFIG["challenge_fail"])
            )
            coins_mult *= multiplier
            xp_mult *= multiplier
        elif mode == "daily":
            coins_mult *= float(REWARD_CONFIG["daily_bonus"])
            xp_mult *= float(REWARD_CONFIG["daily_bonus"])
        elif mode == "club":
            coins_mult *= float(REWARD_CONFIG["club_bonus"])
            xp_mult *= float(REWARD_CONFIG["club_bonus"])
        elif mode == "pvp":
            coins_mult *= float(REWARD_CONFIG["pvp_bonus"])
            xp_mult *= float(REWARD_CONFIG["pvp_bonus"])

        if daily_completed >= int(REWARD_CONFIG["full_reward_runs_per_day"]):
            coins_mult *= float(REWARD_CONFIG["farm_coins"])
            xp_mult *= float(REWARD_CONFIG["farm_xp"])

        return coins_mult, xp_mult

    def result_data(self, state: dict[str, Any]) -> dict[str, Any]:
        picks = state.get("picks", [])
        return {
            "score": self.final_score(state),
            "mode": state.get("mode"),
            "difficulty": state.get("difficulty"),
            "difficulty_label": state.get("difficulty_label"),
            "challenge": state.get("challenge"),
            "challenge_title": state.get("challenge_title"),
            "challenge_description": state.get("challenge_description"),
            "formation": state.get("formation"),
            "picks": picks,
            "captain": state.get("captain"),
            "chemistry": int(state.get("chemistry", 0)),
            "chemistry_links": state.get("chemistry_links", []),
            "average_ovr": float(state.get("average_ovr", 0.0)),
            "line_ratings": state.get("line_ratings", {}),
            "overall_rating": int(state.get("overall_rating", 0)),
            "position_matches": int(state.get("position_matches", 0)),
            "conditions": state.get("conditions", []),
            "conditions_passed": bool(state.get("conditions_passed", False)),
            "total_rounds": int(state.get("total_rounds", 0)),
            "pvp_ready": state.get("mode") == "pvp" and len(picks) == 11,
        }
