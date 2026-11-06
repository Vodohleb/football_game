"""Common interface for external football data providers.

Every provider adapter lives behind this interface so business logic never
talks to a specific API. Keys are read from settings on the backend only.
"""

from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import httpx

from app.core.config import settings


class ImporterError(RuntimeError):
    """Raised when an external provider cannot fulfil a request."""


@dataclass(slots=True)
class PlayerRecord:
    external_id: str
    full_name: str
    short_name: str
    nationality: str
    primary_position: str
    current_club: str
    league: str
    birth_date: date | None = None
    secondary_positions: list[str] = field(default_factory=list)
    height_cm: int | None = None
    preferred_foot: str | None = None
    gender: str = "male"
    photo_url: str | None = None
    provider: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ImporterCapabilities:
    players: bool = True
    clubs: bool = False
    leagues: bool = False
    images: bool = False
    career: bool = False


class BasePlayerImporter(ABC):
    """Provider-agnostic importer with basic rate limiting and error handling."""

    provider: str = "base"
    capabilities = ImporterCapabilities()
    min_request_interval = 0.25

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        page_size: int | None = None,
        timeout: float = 20.0,
    ) -> None:
        self._client = client
        self._owns_client = client is None
        self.page_size = page_size or settings.player_import_page_size
        self._timeout = timeout
        self._rate_lock = asyncio.Lock()
        self._last_request_at = 0.0

    async def __aenter__(self) -> BasePlayerImporter:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self._timeout)
        return self._client

    async def close(self) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        async with self._rate_lock:
            elapsed = time.monotonic() - self._last_request_at
            if elapsed < self.min_request_interval:
                await asyncio.sleep(self.min_request_interval - elapsed)
            try:
                response = await self.client.get(url, params=params, headers=headers)
            except httpx.HTTPError as exc:  # pragma: no cover - network dependent
                raise ImporterError(f"{self.provider}: request failed: {exc}") from exc
            finally:
                self._last_request_at = time.monotonic()

        if response.status_code == 429:
            raise ImporterError(f"{self.provider}: rate limit exceeded")
        if response.status_code >= 400:
            raise ImporterError(
                f"{self.provider}: HTTP {response.status_code}: {response.text[:200]}"
            )
        try:
            payload = response.json()
        except ValueError as exc:  # pragma: no cover - provider dependent
            raise ImporterError(
                f"{self.provider}: invalid JSON response"
            ) from exc
        if not isinstance(payload, dict):
            raise ImporterError(f"{self.provider}: unexpected response shape")
        return {str(key): value for key, value in payload.items()}

    @abstractmethod
    async def fetch_players(
        self, *, page: int = 1, league: str | None = None, season: int | None = None
    ) -> list[PlayerRecord]:
        """Return a page of normalized player records."""

    @abstractmethod
    async def fetch_player(self, external_id: str) -> PlayerRecord | None:
        """Return a single player by provider id."""

    async def search(self, name: str) -> list[PlayerRecord]:
        players = await self.fetch_players(page=1)
        needle = name.strip().lower()
        return [
            player
            for player in players
            if needle in player.full_name.lower()
            or needle in player.short_name.lower()
        ]

    async def fetch_teams(self) -> list[dict[str, Any]]:
        return []

    async def fetch_leagues(self) -> list[dict[str, Any]]:
        return []

    async def fetch_career(self, external_id: str) -> list[dict[str, Any]]:
        return []

    async def fetch_images(self, external_id: str) -> dict[str, str | None]:
        player = await self.fetch_player(external_id)
        return {"photo_url": player.photo_url if player else None}


def utcnow() -> datetime:
    return datetime.now().astimezone()
