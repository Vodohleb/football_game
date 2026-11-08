"""External player data adapters.

Usage:
    async with get_importer("api_football") as importer:
        report = await sync_players(db, importer, pages=1)
"""

from typing import Any

from app.modules.players.importers.api_football_importer import (
    ApiFootballImporter,
)
from app.modules.players.importers.base import (
    BasePlayerImporter,
    ImporterCapabilities,
    ImporterError,
    PlayerRecord,
)
from app.modules.players.importers.sportmonks_importer import SportmonksImporter
from app.modules.players.importers.thesportsdb_importer import TheSportsDbImporter

IMPORTERS: dict[str, type[BasePlayerImporter]] = {
    "api_football": ApiFootballImporter,
    "sportmonks": SportmonksImporter,
    "thesportsdb": TheSportsDbImporter,
}


def get_importer(provider: str, **kwargs: Any) -> BasePlayerImporter:
    try:
        importer_class = IMPORTERS[provider]
    except KeyError as exc:
        raise ImporterError(f"Unknown provider: {provider}") from exc
    return importer_class(**kwargs)


__all__ = [
    "ApiFootballImporter",
    "BasePlayerImporter",
    "ImporterCapabilities",
    "ImporterError",
    "PlayerRecord",
    "SportmonksImporter",
    "TheSportsDbImporter",
    "get_importer",
]
