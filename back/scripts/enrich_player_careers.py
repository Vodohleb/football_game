"""Enrich the curated mini-game pool with real senior career data.

Career chronologies are parsed from the Wikipedia football biography infobox
(open, attributed data) and stored in ``player_career_entries``.  The script is
idempotent: rows created by a previous run are replaced.

Run inside the backend container:
    python -m scripts.enrich_player_careers
"""

from __future__ import annotations

import asyncio
import os
import re
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers ORM mappers)
from app.core.database import SessionFactory
from app.modules.games.minigames.pool import POPULAR_EXTERNAL_IDS
from app.modules.players.models import PlayerCareerEntry, PlayerCatalog
from app.modules.games.minigames.common import normalize_text

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "ea_fc27_players.json"
UA = "FootballArenaCareerEnricher/1.0 (local development)"
WIKI_API = "https://en.wikipedia.org/w/api.php"
SOURCE = "Wikipedia"
MAX_CONCURRENCY = int(os.getenv("CAREER_CONCURRENCY", "3"))
ONLY_MISSING = os.getenv("CAREER_ONLY_MISSING") == "1"

YOUTH_MARKERS = (
    " u17",
    " u18",
    " u19",
    " u20",
    " u21",
    " u23",
    "youth",
    "academy",
    "reserve",
    " ii",
    "jong",
    "castilla",
)


def _strip_refs(value: str) -> str:
    value = re.sub(r"<ref[^>]*>.*?</ref>", "", value, flags=re.S | re.I)
    value = re.sub(r"<ref[^>]*/>", "", value, flags=re.I)
    value = re.sub(r"<!--.*?-->", "", value, flags=re.S)
    return value


def clean_wiki(value: str) -> str:
    value = _strip_refs(value)
    value = re.sub(
        r"\{\{(?:flagicon|flag|fb|fba|sort|sortname|birth date and age|"
        r"birth date|bda|death date and age)[^{}]*\}\}",
        "",
        value,
        flags=re.I,
    )
    for _ in range(4):
        value = re.sub(r"\{\{[^{}]*\}\}", "", value)
    value = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", value)
    value = re.sub(r"\[https?://[^\s\]]+\s+([^\]]+)\]", r"\1", value)
    value = re.sub(r"\[https?://[^\]]+\]", "", value)
    value = value.replace("'''", "").replace("''", "")
    value = value.replace("&nbsp;", " ").replace("–", "-")
    value = value.replace("→", " ").replace("←", " ")
    value = re.sub(r"\(loan(?:\s+return)?\)", "", value, flags=re.I)
    return " ".join(value.split()).strip(" ,;|")


def parse_years(value: str) -> tuple[int | None, int | None]:
    raw = value.strip()
    years = [int(item) for item in re.findall(r"\b(19\d{2}|20\d{2})\b", raw)]
    if not years:
        return None, None
    if re.search(r"[-\u2013\u2014]\s*$", raw):
        return years[0], None
    if len(years) == 1:
        return years[0], years[0]
    return years[0], years[1]


def _is_senior_team(name: str) -> bool:
    if re.search(r"\s(?:II|B|2)$", name):
        return False
    lowered = f" {name.lower()}"
    return not any(marker in lowered for marker in YOUTH_MARKERS)


def parse_career(wikitext: str) -> list[dict[str, Any]]:
    fields: dict[tuple[str, int], str] = {}
    pattern = re.compile(
        r"\|\s*(years|clubs|caps|goals|national_years|national_team|"
        r"national_caps|national_goals)(\d+)\s*=\s*([^\n]*)"
    )
    for match in pattern.finditer(wikitext):
        fields[(match.group(1), int(match.group(2)))] = match.group(3).strip()

    clubs: list[dict[str, Any]] = []
    indexes = sorted(
        {
            index
            for (field, index) in fields
            if field == "clubs" and fields.get(("years", index))
        }
    )
    for index in indexes:
        raw_team = fields.get(("clubs", index), "")
        raw_years = fields.get(("years", index), "")
        team = clean_wiki(raw_team)
        if not team or not _is_senior_team(team):
            continue
        start_year, end_year = parse_years(raw_years)
        if start_year is None:
            continue
        caps_match = re.search(r"\d+", clean_wiki(fields.get(("caps", index), "")))
        goals_match = re.search(
            r"\d+", clean_wiki(fields.get(("goals", index), ""))
        )
        clubs.append(
            {
                "team": team,
                "start_year": start_year,
                "end_year": end_year,
                "appearances": int(caps_match.group(0)) if caps_match else None,
                "goals": int(goals_match.group(0)) if goals_match else None,
                "loan": "loan" in raw_team.lower(),
            }
        )
    return clubs


async def _wiki_json(
    client: httpx.AsyncClient, params: dict[str, Any]
) -> dict[str, Any] | None:
    for attempt in range(4):
        try:
            response = await client.get(
                WIKI_API,
                params={**params, "format": "json", "formatversion": "2"},
                headers={"User-Agent": UA},
                timeout=30,
            )
            if response.status_code == 429:
                await asyncio.sleep(5 * (attempt + 1))
                continue
            if response.status_code != 200:
                return None
            return response.json()
        except httpx.HTTPError:
            await asyncio.sleep(2 * (attempt + 1))
    return None


async def _resolve_page(
    client: httpx.AsyncClient, player: PlayerCatalog
) -> str | None:
    last_name = normalize_text(player.full_name).split()[-1]
    for candidate in (player.full_name, player.short_name):
        try:
            response = await client.get(
                "https://en.wikipedia.org/api/rest_v1/page/summary/"
                + quote(candidate.replace(" ", "_"), safe=""),
                headers={"User-Agent": UA},
                timeout=25,
            )
        except httpx.HTTPError:
            continue
        if response.status_code != 200:
            continue
        title = response.json().get("title")
        if title and last_name in normalize_text(title):
            return title

    search = await _wiki_json(
        client,
        {
            "action": "query",
            "list": "search",
            "srsearch": f"{player.full_name} footballer",
            "srlimit": 1,
        },
    )
    title = None
    if search:
        results = search.get("query", {}).get("search", [])
        if results:
            title = results[0].get("title")
    if not title:
        return None
    if last_name not in normalize_text(title):
        return None
    return title


async def _fetch_wikitext(
    client: httpx.AsyncClient, title: str
) -> str | None:
    payload = await _wiki_json(
        client,
        {
            "action": "parse",
            "page": title,
            "prop": "wikitext",
            "redirects": "1",
        },
    )
    if not payload:
        return None
    return payload.get("parse", {}).get("wikitext")


async def enrich_player(
    db: AsyncSession,
    client: httpx.AsyncClient,
    player: PlayerCatalog,
    semaphore: asyncio.Semaphore,
) -> tuple[str, int]:
    async with semaphore:
        title = await _resolve_page(client, player)
        if not title:
            return "no-page", 0
        wikitext = await _fetch_wikitext(client, title)
        if not wikitext:
            return "no-wikitext", 0
        clubs = parse_career(wikitext)
        if len(clubs) < 2:
            return "not-enough-clubs", len(clubs)
        await asyncio.sleep(1.0 if ONLY_MISSING else 0.35)

    await db.execute(
        delete(PlayerCareerEntry).where(
            PlayerCareerEntry.player_id == player.id,
            PlayerCareerEntry.source.in_(
                ("Wikipedia", "curated-football-catalog", "card-snapshot")
            ),
        )
    )
    for club in clubs:
        start = date(club["start_year"], 7, 1)
        end = (
            date(club["end_year"], 6, 30)
            if club["end_year"] and club["end_year"] != club["start_year"]
            else None
        )
        db.add(
            PlayerCareerEntry(
                player_id=player.id,
                team_name=club["team"],
                team_type="club",
                league=None,
                start_date=start,
                end_date=end,
                appearances=club["appearances"],
                goals=club["goals"],
                trophies=[],
                source=SOURCE,
                verified_at=datetime.now(UTC).date(),
                is_active=True,
            )
        )
    return "ok", len(clubs)


async def enrich_all(db: AsyncSession) -> dict[str, Any]:
    players_result = (
        await db.execute(
            select(PlayerCatalog)
            .where(
                PlayerCatalog.external_id.in_(POPULAR_EXTERNAL_IDS),
                PlayerCatalog.is_active.is_(True),
            )
            .order_by(PlayerCatalog.full_name)
        )
    ).scalars()
    players = list(players_result)
    if ONLY_MISSING and players:
        counts = dict(
            (
                await db.execute(
                    select(
                        PlayerCareerEntry.player_id,
                        func.count(PlayerCareerEntry.id),
                    )
                    .where(
                        PlayerCareerEntry.player_id.in_(
                            [player.id for player in players]
                        ),
                        PlayerCareerEntry.is_active.is_(True),
                        PlayerCareerEntry.source == SOURCE,
                        PlayerCareerEntry.team_type == "club",
                    )
                    .group_by(PlayerCareerEntry.player_id)
                )
            ).all()
        )
        players = [
            player for player in players if counts.get(player.id, 0) < 2
        ]
    limit = int(os.getenv("CAREER_LIMIT", "0"))
    if limit:
        players = players[:limit]
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
    report: dict[str, int] = {}
    enriched = 0
    async with httpx.AsyncClient(follow_redirects=True) as client:
        tasks = [
            enrich_player(db, client, player, semaphore)
            for player in players
        ]
        for index, result in enumerate(
            await asyncio.gather(*tasks), start=1
        ):
            status, count = result
            report[status] = report.get(status, 0) + 1
            if status == "ok":
                enriched += 1
            if index % 10 == 0:
                await db.commit()
                print(f"  {index}/{len(tasks)} processed")
    await db.commit()
    return {"enriched": enriched, "status": report}


async def _main() -> None:
    async with SessionFactory() as db:
        report = await enrich_all(db)
    print(report)


if __name__ == "__main__":
    asyncio.run(_main())
