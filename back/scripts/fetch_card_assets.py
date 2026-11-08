"""Download local country flags, club crests and league logos.

The player portraits already come from the public EA ratings pages. This script
uses the same public source for:
  * national team flags (EA ``nationality.imageUrl``)
  * club crests (EA ``teamGroups[].teams[].imageUrl``)
  * league logos (curated Wikimedia file list in data/league_logos.json)

Everything is stored under ``media/`` so the local project does not depend on
remote image hosts at runtime. Leagues without a usable logo get a generated
shield fallback.

Run inside the backend container:
    docker exec football_game-backend-1 python -m scripts.fetch_card_assets
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import func, select, text

from app.core.database import SessionFactory
from app.modules.cards.models import PlayerCard
from app.modules.catalog.countries import nationality_code
from app.modules.catalog.models import Club, Country, League

ROOT = Path(__file__).resolve().parents[1]
MEDIA_ROOT = ROOT / "media"
FLAG_DIR = MEDIA_ROOT / "flags"
CLUB_DIR = MEDIA_ROOT / "clubs"
LEAGUE_DIR = MEDIA_ROOT / "leagues"
DATA_DIR = ROOT / "data"
LEAGUE_CACHE = DATA_DIR / "league_logos.json"
MANIFEST = DATA_DIR / "card_assets_manifest.json"

EA_FILTERS_URL = "https://www.ea.com/games/ea-sports-fc/ratings?page=1"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
)
IMAGE_HEADERS = {
    "User-Agent": UA,
    "Accept": "image/png,image/jpeg,image/webp,image/svg+xml,*/*;q=0.8",
    "Referer": "https://www.ea.com/",
}
WIKI_HEADERS = {
    "User-Agent": "FootballArenaLocal/1.0 (local fan project; contact: local)",
    "Accept": "image/png,image/jpeg,image/webp,image/svg+xml,*/*;q=0.8",
}


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = value.encode("ascii", "ignore").decode("ascii")
    value = value.lower()
    value = re.sub(
        r"\b(fc|cf|sc|ac|afc|club|football|de|the)\b", " ", value
    )
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value or "league"


def fetch_json(url: str, headers: dict[str, str]) -> Any:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def fetch_ea_filters() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    request = urllib.request.Request(
        EA_FILTERS_URL, headers={"User-Agent": UA}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        html = response.read().decode("utf-8", "replace")
    match = re.search(
        r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
        html,
        re.S,
    )
    if not match:
        raise RuntimeError("EA ratings page does not contain __NEXT_DATA__")
    page = json.loads(match.group(1))["props"]["pageProps"]
    filters = page["ratingsFilters"]

    countries = {
        item["label"]: item
        for item in filters.get("nationality", [])
        if item.get("label") and item.get("imageUrl")
    }
    clubs: dict[str, dict[str, Any]] = {}
    for group in filters.get("teamGroups", []):
        for team in group.get("teams", []):
            if team.get("label") and team.get("imageUrl"):
                clubs[normalize(team["label"])] = team
    return countries, clubs


def register_asset(stem: Path, url: str, headers: dict[str, str]) -> str:
    """Download once and return a browser URL under /media."""

    existing = sorted(Path(stem.parent).glob(stem.name + ".*"))
    if existing:
        return "/media/" + existing[0].relative_to(MEDIA_ROOT).as_posix()

    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
        content_type = response.headers.get_content_type()
    if len(data) < 200:
        raise RuntimeError(f"too small image: {url}")

    extension = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/webp": ".webp",
        "image/svg+xml": ".svg",
        "image/avif": ".avif",
        "image/gif": ".gif",
    }.get(content_type)
    if extension is None:
        extension = Path(urllib.parse.urlparse(url).path).suffix or ".png"

    target = Path(str(stem) + extension)
    target.write_bytes(data)
    return "/media/" + target.relative_to(MEDIA_ROOT).as_posix()


def fallback_league_badge(name: str, slug: str) -> str:
    target = LEAGUE_DIR / f"{slug}.svg"
    if target.exists():
        return "/media/leagues/" + target.name
    words = [word for word in re.split(r"[^A-Za-z0-9]+", name) if word]
    initials = "".join(word[0] for word in words[:3]).upper() or "LG"
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()
    hue = int(digest[:4], 16) % 360
    secondary = (hue + 42) % 360
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="hsl({hue} 70% 46%)"/>
      <stop offset="1" stop-color="hsl({secondary} 78% 24%)"/>
    </linearGradient>
    <radialGradient id="shine" cx="30%" cy="18%" r="70%">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.45"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <path d="M128 14 L232 54 V132 C232 190 184 228 128 246 72 228 24 190 24 132 V54 Z"
        fill="url(#g)" stroke="#ffffff" stroke-opacity="0.55" stroke-width="6"/>
  <path d="M128 14 L232 54 V132 C232 190 184 228 128 246 72 228 24 190 24 132 V54 Z"
        fill="url(#shine)"/>
  <circle cx="128" cy="132" r="46" fill="#08111d" fill-opacity="0.35"
          stroke="#ffffff" stroke-opacity="0.4" stroke-width="3"/>
  <text x="128" y="144" text-anchor="middle" font-family="Arial, sans-serif"
        font-size="34" font-weight="900" fill="#ffffff">{initials}</text>
  <path d="M92 202 H164" stroke="#ffffff" stroke-opacity="0.7" stroke-width="4"
        stroke-linecap="round"/>
</svg>"""
    target.write_text(svg, encoding="utf-8")
    return "/media/leagues/" + target.name


def main() -> None:
    FLAG_DIR.mkdir(parents=True, exist_ok=True)
    CLUB_DIR.mkdir(parents=True, exist_ok=True)
    LEAGUE_DIR.mkdir(parents=True, exist_ok=True)

    print("Fetching EA filters (countries and clubs)...")
    countries_ea, clubs_ea = fetch_ea_filters()
    league_cache = (
        json.loads(LEAGUE_CACHE.read_text(encoding="utf-8"))
        if LEAGUE_CACHE.exists()
        else {}
    )

    payload = json.loads(
        (DATA_DIR / "ea_fc27_players.json").read_text(encoding="utf-8")
    )
    player_nationalities = sorted(
        {
            player.get("nationality")
            for player in payload["players"]
            if player.get("nationality")
        }
    )
    player_clubs = sorted(
        {
            player.get("club")
            for player in payload["players"]
            if player.get("club")
        }
    )
    player_leagues = sorted(
        {
            player.get("league")
            for player in payload["players"]
            if player.get("league")
        }
    )

    jobs: list[tuple[str, Path, dict[str, str], str]] = []
    flag_urls: dict[str, str] = {}
    club_urls: dict[str, str] = {}
    league_urls: dict[str, str] = {}

    for name in player_nationalities:
        item = countries_ea.get(name)
        if item:
            flag_urls[name] = str(
                FLAG_DIR / f"ea-{item['id']}"
            )
            jobs.append(
                (
                    name,
                    Path(flag_urls[name]),
                    item["imageUrl"],
                    "flag",
                )
            )

    for name in player_clubs:
        item = clubs_ea.get(normalize(name))
        if item:
            club_urls[name] = str(CLUB_DIR / f"ea-{item['id']}")
            jobs.append(
                (
                    name,
                    Path(club_urls[name]),
                    item["imageUrl"],
                    "club",
                )
            )

    for name in player_leagues:
        cached = league_cache.get(name) or {}
        url = cached.get("url")
        slug = slugify(name)
        if url:
            league_urls[name] = str(LEAGUE_DIR / slug)
            jobs.append((name, Path(league_urls[name]), url, "league"))
        else:
            league_urls[name] = fallback_league_badge(name, slug)

    downloaded_flags: dict[str, str] = {}
    downloaded_clubs: dict[str, str] = {}
    downloaded_leagues: dict[str, str] = {}
    errors: list[dict[str, str]] = []

    def run_job(job: tuple[str, Path, str, str]) -> tuple[str, str, str]:
        name, stem, url, kind = job
        try:
            headers = IMAGE_HEADERS if kind != "league" else WIKI_HEADERS
            return name, kind, register_asset(stem, url, headers)
        except Exception as exc:  # pragma: no cover - network dependent
            return name, kind, f"ERROR:{exc}"

    print(f"Downloading {len(jobs)} images...")
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(run_job, job) for job in jobs]
        for index, future in enumerate(as_completed(futures), start=1):
            name, kind, result = future.result()
            if result.startswith("ERROR:"):
                errors.append({"name": name, "kind": kind, "error": result})
            elif kind == "flag":
                downloaded_flags[name] = result
            elif kind == "club":
                downloaded_clubs[name] = result
            elif kind == "league":
                downloaded_leagues[name] = result
            if index % 50 == 0:
                print(f"  {index}/{len(jobs)}")

    # Fallbacks for failed league downloads.
    for name in player_leagues:
        if name not in downloaded_leagues:
            downloaded_leagues[name] = fallback_league_badge(
                name, slugify(name)
            )

    async def update_database() -> dict[str, int]:
        async with SessionFactory() as db:
            countries = (
                await db.execute(select(Country))
            ).scalars().all()
            for country in countries:
                if country.flag_url is None:
                    country.flag_url = downloaded_flags.get(country.name)
                if country.code is None:
                    country.code = nationality_code(country.name)

            clubs = (await db.execute(select(Club))).scalars().all()
            for club in clubs:
                if club.logo_url is None:
                    club.logo_url = downloaded_clubs.get(club.name)

            leagues = (await db.execute(select(League))).scalars().all()
            for league in leagues:
                if league.logo_url is None:
                    league.logo_url = downloaded_leagues.get(league.name)

            await db.flush()

            await db.execute(
                text(
                    """
                    UPDATE player_cards c
                    SET flag_url = co.flag_url,
                        nationality_id = COALESCE(c.nationality_id, co.id),
                        nationality_code = COALESCE(c.nationality_code, co.code)
                    FROM player_catalog p
                    JOIN countries co ON co.name = p.nationality
                    WHERE c.player_id = p.id
                      AND co.flag_url IS NOT NULL
                    """
                )
            )
            await db.execute(
                text(
                    """
                    UPDATE player_cards c
                    SET club_logo_url = cl.logo_url,
                        club_id = COALESCE(c.club_id, cl.id)
                    FROM player_catalog p
                    JOIN clubs cl ON cl.name = p.current_club
                    WHERE c.player_id = p.id
                      AND cl.logo_url IS NOT NULL
                    """
                )
            )
            await db.execute(
                text(
                    """
                    UPDATE player_cards c
                    SET league_logo_url = lg.logo_url,
                        league_id = COALESCE(c.league_id, lg.id)
                    FROM player_catalog p
                    JOIN leagues lg ON lg.name = p.league
                    WHERE c.player_id = p.id
                      AND lg.logo_url IS NOT NULL
                    """
                )
            )
            await db.commit()

            totals = {}
            for label, model, column in (
                ("flags", Country, "flag_url"),
                ("clubs", Club, "logo_url"),
                ("leagues", League, "logo_url"),
            ):
                totals[label] = int(
                    await db.scalar(
                        select(func.count())
                        .select_from(model)
                        .where(getattr(model, column).is_not(None))
                    )
                    or 0
                )
            total_cards = int(
                await db.scalar(select(func.count()).select_from(PlayerCard))
                or 0
            )
            cards_with_all = int(
                await db.scalar(
                    select(func.count())
                    .select_from(PlayerCard)
                    .where(
                        PlayerCard.flag_url.is_not(None),
                        PlayerCard.club_logo_url.is_not(None),
                        PlayerCard.league_logo_url.is_not(None),
                    )
                )
                or 0
            )
            totals["cards"] = total_cards
            totals["cards_with_all"] = cards_with_all
            return totals

    print("Updating database...")
    totals = asyncio.run(update_database())

    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        "clubs": {
            "total": len(player_clubs),
            "downloaded": len(downloaded_clubs),
            "missing": sorted(set(player_clubs) - set(downloaded_clubs)),
        },
        "flags": {
            "total": len(player_nationalities),
            "downloaded": len(downloaded_flags),
            "missing": sorted(
                set(player_nationalities) - set(downloaded_flags)
            ),
        },
        "leagues": {
            "total": len(player_leagues),
            "downloaded": sum(
                1 for name in player_leagues if league_cache.get(name, {}).get("url")
            ),
            "fallback": sorted(
                name for name in player_leagues if not league_cache.get(name, {}).get("url")
            ),
        },
        "database": totals,
        "errors": errors,
    }
    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
