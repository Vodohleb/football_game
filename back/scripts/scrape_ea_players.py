"""Scrape the public EA SPORTS FC 27 ratings pages.

The project is fully local and the user explicitly requested real players and
their portraits. This script downloads the public ratings JSON embedded into
the EA ratings pages, joins height/weight from an open FC24 CSV, downloads the
portraits and stores optimized local WebP files.

Run:
    python -m scripts.scrape_ea_players --pages 5
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PIL import Image

EA_RATINGS_URL = "https://www.ea.com/games/ea-sports-fc/ratings"
FC24_CSV_URL = (
    "https://raw.githubusercontent.com/Nithyon/FC24LINEARREGRESSION/main/"
    "Nithiyon/male_fc_24_players.csv"
)
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
)
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_JSON = ROOT / "data" / "ea_fc27_players.json"
IMAGE_DIR = ROOT / "media" / "players"
SOFIFA_IMAGE_URL = (
    "https://cdn.sofifa.net/players/{folder:03d}/{file:03d}/{version}_240.png"
)
SOFIFA_VERSIONS = ("26", "25", "24", "23", "22", "21", "20")


def fetch(
    url: str, *, timeout: int = 60, referer: str = "https://www.ea.com/"
) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,image/avif,image/webp,image/png,application/json,*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "identity",
            "Referer": referer,
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def parse_next_data(html: str) -> dict[str, Any]:
    match = re.search(
        r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
        html,
        re.S,
    )
    if not match:
        raise RuntimeError("EA page does not contain __NEXT_DATA__")
    return json.loads(match.group(1))


def clean_name(value: str | None) -> str:
    return (value or "").strip()


def short_name(first: str, last: str, common: str | None) -> str:
    if common and common.strip():
        parts = common.strip().split()
        if len(parts) >= 2:
            return f"{parts[0][0]}. {' '.join(parts[1:])}"
        return common.strip()
    last_parts = [part for part in last.split() if part]
    if not last_parts:
        return first
    return f"{first[:1]}. {' '.join(last_parts)}"


def parse_birthdate(value: str | None) -> str | None:
    if not value:
        return None
    text = value.split(" ")[0]
    try:
        month, day, year = text.split("/")
        return f"{int(year):04d}-{int(month):02d}-{int(day):02d}"
    except (ValueError, TypeError):
        return None


def to_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(float(str(value).replace(",", ".")))
    except (TypeError, ValueError):
        return None


def preferred_foot(value: int | None) -> str | None:
    if value == 1:
        return "right"
    if value == 2:
        return "left"
    if value == 0:
        return "both"
    return None


def fetch_fc24_heights() -> dict[int, dict[str, Any]]:
    """Map EA player id -> height/weight from an open FC24 dataset."""
    result: dict[int, dict[str, Any]] = {}
    try:
        content = fetch(FC24_CSV_URL, timeout=120).decode("utf-8-sig")
    except Exception as exc:  # pragma: no cover - network dependent
        print(f"WARN: could not load FC24 CSV for heights: {exc}")
        return result
    reader = csv.DictReader(io.StringIO(content))
    for row in reader:
        url = row.get("url") or ""
        match = re.search(r"/player-ratings/[^/]+/(\d+)", url)
        if not match:
            continue
        ea_id = int(match.group(1))
        height = row.get("height") or ""
        weight = row.get("weight") or ""
        height_cm = None
        weight_kg = None
        match_height = re.search(r"(\d+)\s*CM", height, re.I)
        if match_height:
            height_cm = int(match_height.group(1))
        match_weight = re.search(r"(\d+)\s*KG", weight, re.I)
        if match_weight:
            weight_kg = int(match_weight.group(1))
        result[ea_id] = {
            "height_cm": height_cm,
            "weight_kg": weight_kg,
        }
    return result


def collect_players(pages: int) -> list[dict[str, Any]]:
    players: list[dict[str, Any]] = []
    seen: set[int] = set()
    for page in range(1, pages + 1):
        url = f"{EA_RATINGS_URL}?page={page}"
        print(f"Fetching EA ratings page {page}...")
        html = fetch(url).decode("utf-8", errors="replace")
        data = parse_next_data(html)
        items = data["props"]["pageProps"]["ratingDetails"]["items"]
        print(f"  {len(items)} players")
        for item in items:
            ea_id = int(item["id"])
            if ea_id in seen:
                continue
            seen.add(ea_id)
            players.append(item)
        time.sleep(0.4)
    return players


def player_record(
    item: dict[str, Any], extras: dict[int, dict[str, Any]]
) -> dict[str, Any]:
    ea_id = int(item["id"])
    first = clean_name(item.get("firstName"))
    last = clean_name(item.get("lastName"))
    common = clean_name(item.get("commonName")) or None
    full_name = common or " ".join(part for part in (first, last) if part)
    stats = item.get("stats") or {}
    extra = extras.get(ea_id, {})
    position = (item.get("position") or {}).get("shortLabel") or "CM"
    secondary = [
        alt.get("shortLabel")
        for alt in item.get("alternatePositions") or []
        if alt.get("shortLabel")
    ]
    gender_label = (item.get("gender") or {}).get("label") or ""
    return {
        "ea_id": ea_id,
        "rank": item.get("rank"),
        "first_name": first,
        "last_name": last,
        "common_name": common,
        "full_name": full_name,
        "short_name": short_name(first, last, common),
        "birth_date": parse_birthdate(item.get("birthdate")),
        "nationality": (item.get("nationality") or {}).get("label"),
        "gender": "female" if "Women" in gender_label else "male",
        "position": position,
        "secondary_positions": secondary,
        "club": (item.get("team") or {}).get("label"),
        "league": item.get("leagueName"),
        "overall": stats.get("overall", item.get("overallRating")),
        "height_cm": to_int(extra.get("height_cm") or item.get("height")),
        "weight_kg": to_int(extra.get("weight_kg") or item.get("weight")),
        "preferred_foot": preferred_foot(item.get("preferredFoot")),
        "skill_moves": item.get("skillMoves"),
        "weak_foot": item.get("weakFootAbility"),
        "stats": {
            "pace": (stats.get("pac") or {}).get("value"),
            "shooting": (stats.get("sho") or {}).get("value"),
            "passing": (stats.get("pas") or {}).get("value"),
            "dribbling": (stats.get("dri") or {}).get("value"),
            "defending": (stats.get("def") or {}).get("value"),
            "physical": (stats.get("phy") or {}).get("value"),
            "acceleration": (stats.get("acceleration") or {}).get("value"),
            "sprint_speed": (stats.get("sprintSpeed") or {}).get("value"),
            "finishing": (stats.get("finishing") or {}).get("value"),
            "short_passing": (stats.get("shortPassing") or {}).get("value"),
            "ball_control": (stats.get("ballControl") or {}).get("value"),
            "reactions": (stats.get("reactions") or {}).get("value"),
            "composure": (stats.get("composure") or {}).get("value"),
            "interceptions": (stats.get("interceptions") or {}).get("value"),
            "standing_tackle": (stats.get("standingTackle") or {}).get("value"),
            "sliding_tackle": (stats.get("slidingTackle") or {}).get("value"),
            "strength": (stats.get("strength") or {}).get("value"),
            "stamina": (stats.get("stamina") or {}).get("value"),
        },
        "goalkeeper": {
            "diving": (stats.get("gkDiving") or {}).get("value"),
            "handling": (stats.get("gkHandling") or {}).get("value"),
            "kicking": (stats.get("gkKicking") or {}).get("value"),
            "positioning": (stats.get("gkPositioning") or {}).get("value"),
            "reflexes": (stats.get("gkReflexes") or {}).get("value"),
        },
        "abilities": [
            ability.get("label")
            for ability in item.get("playerAbilities") or []
            if ability.get("label")
        ],
        "photo_url": f"/media/players/ea-{ea_id}.webp",
        "source_url": (
            f"{EA_RATINGS_URL}/player-ratings/{ea_id}"
        ),
        "avatar_source": item.get("avatarUrl"),
    }


def process_image(item: dict[str, Any]) -> tuple[int, bool]:
    ea_id = int(item["ea_id"])
    target = IMAGE_DIR / f"ea-{ea_id}.webp"
    if target.exists() and target.stat().st_size > 1000:
        return ea_id, True

    folder, file_number = divmod(ea_id, 1000)
    candidates: list[tuple[str, str]] = [
        (
            SOFIFA_IMAGE_URL.format(
                folder=folder, file=file_number, version=version
            ),
            "https://sofifa.com/",
        )
        for version in SOFIFA_VERSIONS
    ]
    avatar = item.get("avatar_source")
    if avatar and int(item.get("rank") or 99999) <= 500:
        candidates.append((avatar, "https://www.ea.com/"))

    for url, referer in candidates:
        try:
            payload = fetch(url, timeout=20, referer=referer)
            with Image.open(BytesIO(payload)) as image:
                image = image.convert("RGBA")
                image.thumbnail((256, 256), Image.Resampling.LANCZOS)
                image.save(target, format="WEBP", quality=86, method=4)
            return ea_id, True
        except Exception:
            continue
    print(f"  WARN image {ea_id}: no source available")
    return ea_id, False


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape EA FC 27 players")
    parser.add_argument("--pages", type=int, default=30)
    parser.add_argument("--no-images", action="store_true")
    args = parser.parse_args()

    print("Loading FC24 height/weight data...")
    extras = fetch_fc24_heights()
    raw_players = collect_players(max(1, args.pages))
    players = [player_record(item, extras) for item in raw_players]
    print(f"Collected {len(players)} players")

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "provider": "ea_fc27",
        "source": EA_RATINGS_URL,
        "generated_at": datetime.now(UTC).isoformat(),
        "players": players,
    }

    if not args.no_images:
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        print("Downloading portraits...")
        failed_ids: set[int] = set()
        with ThreadPoolExecutor(max_workers=16) as executor:
            futures = {
                executor.submit(process_image, item): int(item["ea_id"])
                for item in players
            }
            for index, future in enumerate(as_completed(futures), start=1):
                ea_id, ok = future.result()
                if not ok:
                    failed_ids.add(ea_id)
                if index % 100 == 0:
                    print(f"  {index}/{len(futures)} processed")
        for player in players:
            if int(player["ea_id"]) in failed_ids:
                player["photo_url"] = None
        print(
            f"Portraits ready: {len(players) - len(failed_ids)}/"
            f"{len(players)}"
        )

    OUTPUT_JSON.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
