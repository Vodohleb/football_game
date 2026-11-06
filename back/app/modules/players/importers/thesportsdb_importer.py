"""TheSportsDB adapter.

Only used for supplementary player metadata. Media should be reused only when
the license for a concrete asset is confirmed and recorded in media metadata.
"""

from __future__ import annotations

import re
from typing import Any

from app.core.config import settings
from app.modules.players.importers.base import (
    BasePlayerImporter,
    ImporterCapabilities,
    ImporterError,
    PlayerRecord,
)
from app.modules.players.importers.mapper import (
    normalize_position,
    parse_date,
    preferred_foot,
    secondary_positions,
    short_name,
)

_HEIGHT_PATTERN = re.compile(r"(\d+)[.,](\d+)")


def _height_cm(value: Any) -> int | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    match = _HEIGHT_PATTERN.search(text)
    if match:
        meters = f"{match.group(1)}.{match.group(2)}"
        try:
            return int(round(float(meters) * 100))
        except ValueError:
            return None
    digits = re.sub(r"[^0-9]", "", text)
    return int(digits) if digits else None


class TheSportsDbImporter(BasePlayerImporter):
    provider = "thesportsdb"
    capabilities = ImporterCapabilities(
        players=True, clubs=True, leagues=False, images=True, career=False
    )
    min_request_interval = 0.5

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.base_url = settings.thesportsdb_base_url.rstrip("/")
        self.key = settings.thesportsdb_key or "3"

    def _map(self, item: dict[str, Any]) -> PlayerRecord | None:
        full_name = str(item.get("strPlayer") or "").strip()
        if not full_name:
            return None
        position = normalize_position(
            item.get("strPosition") or item.get("strPositionShort")
        )
        photo = item.get("strCutout") or item.get("strThumb") or None
        return PlayerRecord(
            external_id=str(item.get("idPlayer")),
            full_name=full_name,
            short_name=short_name(full_name),
            nationality=str(item.get("strNationality") or "Unknown"),
            primary_position=position,
            secondary_positions=secondary_positions(position),
            current_club=str(item.get("strTeam") or "Free agent"),
            league=str(item.get("strLeague") or "Unknown league"),
            birth_date=parse_date(item.get("dateBorn")),
            height_cm=_height_cm(item.get("strHeight")),
            preferred_foot=preferred_foot(item.get("strSide")),
            gender=str(item.get("strGender") or "male").lower(),
            photo_url=photo,
            provider=self.provider,
            raw=item,
        )

    async def fetch_players(
        self, *, page: int = 1, league: str | None = None, season: int | None = None
    ) -> list[PlayerRecord]:
        # TheSportsDB has no full catalog listing endpoint; use search().
        return []

    async def fetch_player(self, external_id: str) -> PlayerRecord | None:
        payload = await self._get(
            f"{self.base_url}/{self.key}/lookupplayer.php",
            params={"id": external_id},
        )
        players = payload.get("players") or []
        if not players:
            return None
        return self._map(players[0])

    async def search(self, name: str) -> list[PlayerRecord]:
        if not name.strip():
            raise ImporterError("search name is required")
        payload = await self._get(
            f"{self.base_url}/{self.key}/searchplayers.php",
            params={"p": name.strip()},
        )
        return [
            record
            for item in payload.get("player") or []
            if (record := self._map(item)) is not None
        ]
