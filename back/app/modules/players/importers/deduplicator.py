"""Candidate matching for imported players.

Ambiguous matches are never merged automatically: the sync service reports them
so an administrator can review them in the admin panel.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.modules.players.importers.base import PlayerRecord
from app.modules.players.importers.mapper import normalize_name
from app.modules.players.models import PlayerCatalog


@dataclass(slots=True)
class MatchCandidate:
    player: PlayerCatalog
    score: float
    reasons: list[str]


def similarity(record: PlayerRecord, player: PlayerCatalog) -> MatchCandidate | None:
    reasons: list[str] = []
    score = 0.0

    same_name = normalize_name(record.full_name) == normalize_name(player.full_name)
    same_short = normalize_name(record.short_name) == normalize_name(
        player.short_name
    )
    if same_name:
        score += 0.55
        reasons.append("name")
    elif same_short:
        score += 0.35
        reasons.append("short_name")

    if record.birth_date and player.birth_date:
        if record.birth_date == player.birth_date:
            score += 0.3
            reasons.append("birth_date")
        else:
            score -= 0.25

    if (
        record.nationality
        and player.nationality
        and record.nationality.lower() == player.nationality.lower()
    ):
        score += 0.1
        reasons.append("nationality")

    provider_id = (player.external_ids or {}).get(record.provider)
    if provider_id and provider_id == record.external_id:
        score += 0.8
        reasons.append("provider_id")

    if score <= 0:
        return None

    return MatchCandidate(player=player, score=min(score, 1.0), reasons=reasons)


def find_candidate(
    record: PlayerRecord, players: list[PlayerCatalog]
) -> MatchCandidate | None:
    best: MatchCandidate | None = None
    for player in players:
        candidate = similarity(record, player)
        if candidate is None:
            continue
        if best is None or candidate.score > best.score:
            best = candidate
    return best


def is_ambiguous(candidate: MatchCandidate | None) -> bool:
    return candidate is not None and 0.55 <= candidate.score < 0.85
