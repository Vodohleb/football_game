"""API-Football adapter (v3.football.api-sports.io)."""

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


class ApiFootballImporter(BasePlayerImporter):
    provider = "api_football"
    capabilities = ImporterCapabilities(
        players=True, clubs=True, leagues=True, images=True, career=True
    )

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.base_url = settings.api_football_base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        if not settings.api_football_key:
            raise ImporterError("API_FOOTBALL_KEY is not configured")
        return {"x-apisports-key": settings.api_football_key}

    def _map_statistics(self, item: dict[str, Any]) -> PlayerRecord | None:
        player = item.get("player") or {}
        statistics = item.get("statistics") or []
        current = statistics[-1] if statistics else {}
        team = current.get("team") or {}
        league = current.get("league") or {}
        games = current.get("games") or {}
        birth = player.get("birth") or {}

        full_name = " ".join(
            part
            for part in (player.get("firstname"), player.get("lastname"))
            if part
        ).strip() or str(player.get("name") or "").strip()
        if not full_name:
            return None

        position = normalize_position(games.get("position"))
        return PlayerRecord(
            external_id=str(player.get("id")),
            full_name=full_name,
            short_name=short_name(full_name),
            nationality=str(birth.get("nationality") or "Unknown"),
            primary_position=position,
            secondary_positions=secondary_positions(position),
            current_club=str(team.get("name") or "Free agent"),
            league=str(league.get("name") or "Unknown league"),
            birth_date=parse_date(birth.get("date")),
            height_cm=int(birth["height"]) if birth.get("height") else None,
            photo_url=player.get("photo"),
            provider=self.provider,
            raw=item,
        )

    async def fetch_players(
        self, *, page: int = 1, league: str | None = None, season: int | None = None
    ) -> list[PlayerRecord]:
        params: dict[str, Any] = {"page": page}
        if league:
            params["league"] = league
        if season:
            params["season"] = season
        payload = await self._get(
            f"{self.base_url}/players", params=params, headers=self._headers()
        )
        records: list[PlayerRecord] = []
        for item in payload.get("response") or []:
            record = self._map_statistics(item)
            if record is not None:
                records.append(record)
        return records

    async def fetch_player(self, external_id: str) -> PlayerRecord | None:
        payload = await self._get(
            f"{self.base_url}/players",
            params={"id": external_id},
            headers=self._headers(),
        )
        for item in payload.get("response") or []:
            record = self._map_statistics(item)
            if record is not None:
                return record
        return None

    async def search(self, name: str) -> list[PlayerRecord]:
        payload = await self._get(
            f"{self.base_url}/players",
            params={"search": name, "page": 1},
            headers=self._headers(),
        )
        records: list[PlayerRecord] = []
        for item in payload.get("response") or []:
            record = self._map_statistics(item)
            if record is not None:
                records.append(record)
        return records

    async def fetch_teams(self) -> list[dict[str, Any]]:
        payload = await self._get(
            f"{self.base_url}/teams", headers=self._headers()
        )
        return list(payload.get("response") or [])

    async def fetch_leagues(self) -> list[dict[str, Any]]:
        payload = await self._get(
            f"{self.base_url}/leagues", headers=self._headers()
        )
        return list(payload.get("response") or [])
