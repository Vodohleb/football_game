"""Sportmonks adapter (alternative provider).

The adapter exposes the same interface as API-Football. The response mapping is
deliberately isolated here so switching providers does not touch domain logic.
"""

from __future__ import annotations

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
    secondary_positions,
    short_name,
)


class SportmonksImporter(BasePlayerImporter):
    provider = "sportmonks"
    capabilities = ImporterCapabilities(
        players=True, clubs=True, leagues=True, images=True, career=True
    )

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.base_url = settings.sportmonks_base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        if not settings.sportmonks_key:
            raise ImporterError("SPORTMONKS_KEY is not configured")
        return {"Authorization": settings.sportmonks_key}

    def _map(self, item: dict[str, Any]) -> PlayerRecord | None:
        full_name = str(item.get("display_name") or item.get("name") or "").strip()
        if not full_name:
            return None
        position = normalize_position(item.get("position") or item.get("detailed_position"))
        return PlayerRecord(
            external_id=str(item.get("id")),
            full_name=full_name,
            short_name=short_name(full_name),
            nationality=str(item.get("nationality") or "Unknown"),
            primary_position=position,
            secondary_positions=secondary_positions(position),
            current_club=str(item.get("club") or "Free agent"),
            league=str(item.get("league") or "Unknown league"),
            birth_date=parse_date(item.get("date_of_birth")),
            height_cm=item.get("height"),
            preferred_foot=item.get("preferred_foot"),
            gender="male",
            photo_url=item.get("image_path"),
            provider=self.provider,
            raw=item,
        )

    async def fetch_players(
        self, *, page: int = 1, league: str | None = None, season: int | None = None
    ) -> list[PlayerRecord]:
        payload = await self._get(
            f"{self.base_url}/players",
            params={"page": page, "per_page": self.page_size},
            headers=self._headers(),
        )
        return [
            record
            for item in payload.get("data") or []
            if (record := self._map(item)) is not None
        ]

    async def fetch_player(self, external_id: str) -> PlayerRecord | None:
        payload = await self._get(
            f"{self.base_url}/players/{external_id}",
            headers=self._headers(),
        )
        data = payload.get("data") or {}
        return self._map(data) if data else None

    async def search(self, name: str) -> list[PlayerRecord]:
        payload = await self._get(
            f"{self.base_url}/players/search/{name}",
            headers=self._headers(),
        )
        return [
            record
            for item in payload.get("data") or []
            if (record := self._map(item)) is not None
        ]
