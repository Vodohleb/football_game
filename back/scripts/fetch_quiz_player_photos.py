# ruff: noqa: E501
"""Populate quiz portraits from Wikimedia Commons.

Only free Commons files are accepted. The script stores the license and author
in ``player_catalog.photo_source`` and downloads a local 800px rendition to
``media/players``. Missing or non-free images are skipped, so the neutral
Football Arena placeholder remains available.

Run inside the backend container:
    python -m scripts.fetch_quiz_player_photos
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers ORM mappers)
from app.core.config import settings
from app.core.database import SessionFactory
from app.modules.games.minigames.common import normalize_text
from app.modules.players.models import PlayerCatalog

UA = "FootballArenaQuiz/1.0"
WIKI_SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/"
WIKI_API = "https://en.wikipedia.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
MEDIA_DIR = Path(settings.media_root) / "players"
STOP_TOKENS = {"footballer", "football", "player", "júnior", "junior", "jr"}


def _tokens(value: str) -> set[str]:
    return {
        token
        for token in normalize_text(value).split()
        if len(token) >= 4 and token not in STOP_TOKENS
    }


def _title_matches(title: str, candidates: list[str]) -> bool:
    title_tokens = _tokens(title)
    return any(_tokens(candidate) & title_tokens for candidate in candidates)


def _get_json(url: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    query = urllib.parse.urlencode(params or {})
    target = f"{url}?{query}" if query else url
    request = urllib.request.Request(
        target,
        headers={"User-Agent": UA, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 200:
                return None
            return json.load(response)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


async def _get_json_async(
    url: str, params: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    for attempt in range(3):
        payload = await asyncio.to_thread(_get_json, url, params)
        if payload is not None:
            return payload
        await asyncio.sleep(1.5 * (attempt + 1))
    return None


async def _resolve_summary(
    client: Any, player: PlayerCatalog
) -> tuple[dict[str, Any], list[str]] | None:
    candidates = [player.full_name, *(player.alternative_names or [])]
    candidates = [item for item in dict.fromkeys(candidates) if item]
    for candidate in candidates:
        payload = await _get_json_async(
            WIKI_SUMMARY + urllib.parse.quote(candidate.replace(" ", "_"), safe="")
        )
        if not payload:
            continue
        title = payload.get("title") or ""
        has_image = bool(
            (payload.get("originalimage") or {}).get("source")
            or (payload.get("thumbnail") or {}).get("source")
        )
        if title and has_image and _title_matches(title, candidates):
            return payload, candidates

    search = await _get_json_async(
        WIKI_API,
        {
            "action": "query",
            "list": "search",
            "srsearch": f"{player.full_name} footballer",
            "srlimit": 1,
            "format": "json",
            "formatversion": "2",
        },
    )
    if not search:
        return None
    results = search.get("query", {}).get("search", [])
    if not results:
        return None
    title = results[0].get("title")
    if not title or not _title_matches(title, candidates):
        return None
    page = await _get_json_async(
        WIKI_API,
        {
            "action": "query",
            "titles": title,
            "prop": "pageimages",
            "pithumbsize": 800,
            "format": "json",
            "formatversion": "2",
        },
    )
    if not page:
        return None
    pages = page.get("query", {}).get("pages", [])
    if not pages:
        return None
    thumb = pages[0].get("thumbnail", {}).get("source")
    if not thumb:
        return None
    return {"title": title, "thumbnail": {"source": thumb}, "originalimage": {"source": thumb}}, candidates


def _commons_file(original_url: str) -> str | None:
    parsed = urllib.parse.urlparse(original_url)
    if "/wikipedia/commons/" not in parsed.path:
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if "thumb" in parts:
        index = parts.index("thumb")
        name = urllib.parse.unquote(parts[index + 3]) if len(parts) > index + 3 else ""
    else:
        name = urllib.parse.unquote(parts[-1]) if parts else ""
    if not name or name.lower().endswith(".svg"):
        return None
    return name


async def _license_info(client: Any, file_name: str) -> tuple[str, str, str] | None:
    payload = await _get_json_async(
        COMMONS_API,
        {
            "action": "query",
            "titles": f"File:{file_name}",
            "prop": "imageinfo",
            "iiprop": "extmetadata|url",
            "format": "json",
            "formatversion": "2",
        },
    )
    if not payload:
        return None
    pages = payload.get("query", {}).get("pages", [])
    if not pages:
        return None
    info = (pages[0].get("imageinfo") or [{}])[0]
    meta = info.get("extmetadata", {})
    license_name = str(meta.get("LicenseShortName", {}).get("value", "")).strip()
    artist = re.sub(r"<[^>]+>", "", str(meta.get("Artist", {}).get("value", ""))).strip()
    if not license_name or "fair use" in license_name.lower() or "non-free" in license_name.lower():
        return None
    return license_name, artist, str(info.get("url") or "")


def _download(file_name: str, target: Path) -> bool:
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(file_name) + "?width=800"
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            if response.status != 200:
                return False
            data = response.read()
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        return False
    if not data:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return True


async def fetch_player_photo(
    client: Any, player: PlayerCatalog
) -> str | None:
    summary = await _resolve_summary(client, player)
    if not summary:
        return None
    payload, _ = summary
    source_url = (payload.get("originalimage") or {}).get("source") or (
        payload.get("thumbnail") or {}
    ).get("source")
    if not source_url:
        return None
    file_name = _commons_file(source_url)
    if not file_name:
        return None
    license_info = await _license_info(client, file_name)
    if not license_info:
        return None
    license_name, artist, _ = license_info
    suffix = Path(file_name).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
        suffix = ".jpg"
    # Opaque filename: the public state exposes photo_url during guessing, so
    # it must not contain the player's name, slug or stable external id.
    token = hashlib.sha256(str(player.id).encode()).hexdigest()[:20]
    filename = f"quiz-{token}{suffix}"
    target = MEDIA_DIR / filename
    if not target.exists() and not await asyncio.to_thread(_download, file_name, target):
        return None

    player.photo_url = f"{settings.media_url_prefix}/players/{filename}"
    attribution = f"Wikimedia Commons: {file_name} | {license_name}"
    if artist:
        attribution += f" | {artist}"
    player.photo_source = attribution[:255]
    return player.photo_url


async def fetch_all(db: AsyncSession) -> dict[str, int]:
    players = list(
        (
            await db.execute(
                select(PlayerCatalog).where(
                    PlayerCatalog.quiz_enabled.is_(True),
                    PlayerCatalog.is_active.is_(True),
                    PlayerCatalog.photo_url.is_(None),
                )
            )
        ).scalars()
    )
    fetched = 0
    skipped = 0
    for index, player in enumerate(players, start=1):
        photo = await fetch_player_photo(None, player)
        if photo:
            fetched += 1
        else:
            skipped += 1
        if index % 5 == 0:
            await db.commit()
            print(f"  {index}/{len(players)} processed")
        await asyncio.sleep(0.4)
    await db.commit()
    return {"fetched": fetched, "skipped": skipped}


async def _main() -> None:
    async with SessionFactory() as db:
        report = await fetch_all(db)
    print(report)


if __name__ == "__main__":
    asyncio.run(_main())
