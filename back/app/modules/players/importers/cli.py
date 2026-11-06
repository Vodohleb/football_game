"""CLI for provider imports.

Examples:
    python -m app.modules.players.importers.cli api_football --pages 3 --league 39 --season 2025
    python -m app.modules.players.importers.cli thesportsdb --search "Bellingham"
"""

from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import asdict

from app.core.database import SessionFactory
from app.modules.players.importers import get_importer
from app.modules.players.importers.sync_service import sync_players


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Import football players")
    parser.add_argument(
        "provider",
        choices=["api_football", "sportmonks", "thesportsdb"],
        help="External data provider",
    )
    parser.add_argument("--pages", type=int, default=1)
    parser.add_argument("--league", default=None)
    parser.add_argument("--season", type=int, default=None)
    parser.add_argument("--search", default=None)
    parser.add_argument("--no-cards", action="store_true")
    return parser


async def _run(args: argparse.Namespace) -> None:
    async with SessionFactory() as db:
        async with get_importer(args.provider) as importer:
            if args.search:
                records = await importer.search(args.search)
                print(json.dumps([asdict(record) for record in records], default=str))
                return
            report = await sync_players(
                db,
                importer,
                pages=max(1, args.pages),
                league=args.league,
                season=args.season,
                create_cards=not args.no_cards,
            )
            print(json.dumps(report.as_dict(), ensure_ascii=False, default=str))


def main() -> None:
    asyncio.run(_run(_parser().parse_args()))


if __name__ == "__main__":
    main()
