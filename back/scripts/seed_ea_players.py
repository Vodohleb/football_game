"""Seed the EA SPORTS FC 27 player catalog and local portraits.

The scraper writes ``data/ea_fc27_players.json`` and optimized portraits to
``media/players``. This script upserts the catalog, versioned attributes and
base cards, deactivates the old fictional demo catalog and rewrites the demo
pack probabilities so every configured rarity has a non-empty card pool.

Run inside the backend container:
    python -m scripts.seed_ea_players
"""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers all ORM mappers)
from app.core.config import settings
from app.core.database import SessionFactory
from app.modules.cards.models import PlayerCard
from app.modules.catalog.countries import nationality_code
from app.modules.catalog.models import Club, Country, League
from app.modules.packs.models import Pack, PackRarityProbability
from app.modules.players.models import PlayerAttribute, PlayerCatalog
from app.modules.players.rating_engine import rarity_for
from scripts.seed_packs import seed_demo_packs

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "ea_fc27_players.json"
PROVIDER = "ea_fc27"
SEASON = "2026/27"
SEASON_RELEASE_DATE = date(2026, 9, 25)

# Rarities available in the imported EA top-3000 catalog.
PACK_SPECS: dict[str, list[tuple[str, str, bool]]] = {
    "starter": [
        ("rare", "58.00", True),
        ("special", "36.00", False),
        ("world_class", "6.00", False),
    ],
    "gold": [
        ("special", "48.00", False),
        ("world_class", "42.00", True),
        ("icon", "10.00", False),
    ],
    "legend": [
        ("world_class", "38.00", False),
        ("icon", "52.00", True),
        ("legend", "10.00", False),
    ],
}


def _int(value: Any, default: int = 1) -> int:
    try:
        return max(1, min(99, int(value)))
    except (TypeError, ValueError):
        return default


def _date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _photo_url(value: str | None) -> str | None:
    if not value:
        return None
    relative = value.removeprefix(settings.media_url_prefix).lstrip("/")
    path = Path(settings.media_root) / relative
    return value if path.exists() else None


def _short_name(full_name: str) -> str:
    parts = [part for part in full_name.split() if part]
    if len(parts) < 2:
        return full_name
    return f"{parts[0][0]}. {' '.join(parts[1:])}"


def _player_values(record: dict[str, Any]) -> dict[str, Any]:
    ea_id = str(record["ea_id"])
    full_name = record["full_name"]
    return {
        "external_id": f"ea:{ea_id}",
        "full_name": full_name,
        "short_name": record.get("short_name") or _short_name(full_name),
        "nationality": record.get("nationality") or "Unknown",
        "birth_date": _date(record.get("birth_date")),
        "primary_position": record.get("position") or "CM",
        "secondary_positions": record.get("secondary_positions") or [],
        "current_club": record.get("club") or "Free agent",
        "league": record.get("league") or "Unknown league",
        "photo_url": _photo_url(record.get("photo_url")),
        "height_cm": record.get("height_cm"),
        "preferred_foot": record.get("preferred_foot"),
        "gender": record.get("gender") or "male",
        "data_provider": PROVIDER,
        "data_status": "ACTIVE",
        "external_ids": {"ea": ea_id, PROVIDER: ea_id},
        "last_synced_at": datetime.now(UTC),
        "attribute_version": 1,
        "is_active": True,
    }


def _attribute_values(
    record: dict[str, Any], player_id: Any
) -> dict[str, Any]:
    stats = record.get("stats") or {}
    keeper = record.get("goalkeeper") or {}
    is_gk = (record.get("position") or "").upper() == "GK"
    return {
        "player_id": player_id,
        "attribute_version": 1,
        "overall_rating": _int(record.get("overall")),
        "pace": _int(stats.get("pace")),
        "shooting": _int(stats.get("shooting")),
        "passing": _int(stats.get("passing")),
        "dribbling": _int(stats.get("dribbling")),
        "defending": _int(stats.get("defending")),
        "physical": _int(stats.get("physical")),
        "goalkeeper_diving": _int(keeper.get("diving")) if is_gk else None,
        "goalkeeper_handling": _int(keeper.get("handling")) if is_gk else None,
        "goalkeeper_kicking": _int(keeper.get("kicking")) if is_gk else None,
        "goalkeeper_reflexes": _int(keeper.get("reflexes")) if is_gk else None,
        "goalkeeper_speed": None,
        "goalkeeper_positioning": (
            _int(keeper.get("positioning")) if is_gk else None
        ),
        "calculation_source": PROVIDER,
    }


def _card_values(
    record: dict[str, Any],
    player_id: Any,
    catalog: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    stats = record.get("stats") or {}
    overall = _int(record.get("overall"))
    rarity = rarity_for(overall)
    nationality = record.get("nationality") or "Unknown"
    club_name = record.get("club") or "Free agent"
    league_name = record.get("league") or "Unknown league"
    country = catalog["countries"].get(nationality)
    club = catalog["clubs"].get(club_name)
    league = catalog["leagues"].get(league_name)
    return {
        "player_id": player_id,
        "card_name": f"{record['full_name']} FC 27",
        "position": record.get("position") or "CM",
        "rarity": rarity,
        "overall_rating": overall,
        "pace": _int(stats.get("pace")),
        "shooting": _int(stats.get("shooting")),
        "passing": _int(stats.get("passing")),
        "dribbling": _int(stats.get("dribbling")),
        "defending": _int(stats.get("defending")),
        "physical": _int(stats.get("physical")),
        "card_design": PROVIDER,
        "season": SEASON,
        "card_version": 1,
        "release_date": SEASON_RELEASE_DATE,
        "club_id": club.id if club else None,
        "league_id": league.id if league else None,
        "nationality_id": country.id if country else None,
        "club_name": club_name,
        "club_short_name": (club.short_name if club else None) or club_name,
        "league_name": league_name,
        "league_short_name": (league.short_name if league else None) or league_name,
        "nationality_name": nationality,
        "nationality_code": nationality_code(nationality),
        "is_active": True,
    }


CARD_SNAPSHOT_FIELDS = {
    "club_id",
    "league_id",
    "nationality_id",
    "club_name",
    "club_short_name",
    "club_logo_url",
    "league_name",
    "league_short_name",
    "league_logo_url",
    "nationality_name",
    "nationality_code",
    "flag_url",
    "release_date",
    "card_version",
    "special_name",
}


def _assign_card_snapshot(
    card: PlayerCard, values: dict[str, Any]
) -> None:
    """Update ratings, but never rewrite an identity that was already issued."""

    for field, value in values.items():
        if field in CARD_SNAPSHOT_FIELDS and getattr(card, field):
            continue
        setattr(card, field, value)


async def _sync_reference_catalog(
    db: AsyncSession, records: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Create countries/clubs/leagues used by the EA catalog."""

    nationality_names = {
        record.get("nationality") or "Unknown" for record in records
    }
    club_names = {record.get("club") or "Free agent" for record in records}
    league_names = {record.get("league") or "Unknown league" for record in records}

    countries = {
        country.name: country
        for country in (await db.execute(select(Country))).scalars().all()
    }
    for name in sorted(nationality_names):
        if name not in countries:
            country = Country(name=name, code=nationality_code(name))
            db.add(country)
            countries[name] = country
    await db.flush()

    clubs = {
        club.name: club
        for club in (await db.execute(select(Club))).scalars().all()
    }
    for name in sorted(club_names):
        if name not in clubs:
            club = Club(name=name, short_name=name)
            db.add(club)
            clubs[name] = club
    await db.flush()

    leagues = {
        league.name: league
        for league in (await db.execute(select(League))).scalars().all()
    }
    for name in sorted(league_names):
        if name not in leagues:
            league = League(name=name, short_name=name)
            db.add(league)
            leagues[name] = league
    await db.flush()

    return {"countries": countries, "clubs": clubs, "leagues": leagues}


async def _deactivate_legacy(db: AsyncSession) -> tuple[int, int]:
    legacy = or_(
        PlayerCatalog.data_provider.is_(None),
        PlayerCatalog.data_provider.in_(
            ["demo", "curated", "curated-football-catalog"]
        ),
    )
    player_ids = select(PlayerCatalog.id).where(legacy)
    cards_result = await db.execute(
        update(PlayerCard)
        .where(PlayerCard.player_id.in_(player_ids))
        .values(is_active=False)
    )
    players_result = await db.execute(
        update(PlayerCatalog).where(legacy).values(is_active=False)
    )
    return players_result.rowcount or 0, cards_result.rowcount or 0


async def _rewrite_packs(db: AsyncSession) -> None:
    await seed_demo_packs(db)
    for code, specs in PACK_SPECS.items():
        pack = await db.scalar(select(Pack).where(Pack.code == code))
        if pack is None:
            continue
        await db.execute(
            delete(PackRarityProbability).where(
                PackRarityProbability.pack_id == pack.id
            )
        )
        for rarity, probability, guaranteed in specs:
            db.add(
                PackRarityProbability(
                    pack_id=pack.id,
                    rarity=rarity,
                    probability=Decimal(probability),
                    guaranteed=guaranteed,
                )
            )
    await db.commit()


async def seed_ea_players(
    db: AsyncSession, data_file: Path = DATA_FILE
) -> dict[str, int]:
    payload = json.loads(data_file.read_text(encoding="utf-8"))
    records: list[dict[str, Any]] = payload["players"]
    catalog = await _sync_reference_catalog(db, records)

    existing_players = {
        player.external_id: player
        for player in (
            await db.execute(
                select(PlayerCatalog).where(
                    PlayerCatalog.external_id.like("ea:%")
                )
            )
        )
        .scalars()
        .all()
    }
    existing_cards = {
        (card.player_id, card.card_name, card.season): card
        for card in (
            await db.execute(
                select(PlayerCard).where(PlayerCard.season == SEASON)
            )
        )
        .scalars()
        .all()
    }
    existing_attributes = {
        (attribute.player_id, attribute.attribute_version): attribute
        for attribute in (
            await db.execute(
                select(PlayerAttribute).where(
                    PlayerAttribute.attribute_version == 1
                )
            )
        )
        .scalars()
        .all()
    }

    created = 0
    updated = 0
    for index, record in enumerate(records, start=1):
        values = _player_values(record)
        player = existing_players.get(values["external_id"])
        if player is None:
            player = PlayerCatalog(**values)
            db.add(player)
            await db.flush()
            existing_players[values["external_id"]] = player
            created += 1
        else:
            for field, value in values.items():
                setattr(player, field, value)
            updated += 1

        attribute_key = (player.id, 1)
        attribute_values = _attribute_values(record, player.id)
        attribute = existing_attributes.get(attribute_key)
        if attribute is None:
            db.add(PlayerAttribute(**attribute_values))
        else:
            for field, value in attribute_values.items():
                setattr(attribute, field, value)

        card_values = _card_values(record, player.id, catalog)
        card_key = (player.id, card_values["card_name"], SEASON)
        card = existing_cards.get(card_key)
        if card is None:
            db.add(PlayerCard(**card_values))
        else:
            _assign_card_snapshot(card, card_values)

        if index % 250 == 0:
            await db.commit()
            print(f"  {index}/{len(records)} players")

    await db.commit()
    deactivated_players, deactivated_cards = await _deactivate_legacy(db)
    await db.commit()
    await _rewrite_packs(db)

    return {
        "created": created,
        "updated": updated,
        "deactivated_players": deactivated_players,
        "deactivated_cards": deactivated_cards,
        "total": len(records),
    }


async def _main() -> None:
    async with SessionFactory() as db:
        report = await seed_ea_players(db)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(_main())
