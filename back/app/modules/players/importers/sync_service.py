"""Import orchestration: provider records -> catalog, attributes and cards."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.cards.models import PlayerCard
from app.modules.players.importers.base import BasePlayerImporter, PlayerRecord
from app.modules.players.importers.deduplicator import (
    find_candidate,
    is_ambiguous,
)
from app.modules.players.models import (
    DataImportJob,
    PlayerAttribute,
    PlayerCatalog,
)
from app.modules.players.rating_engine import (
    FORMULA_VERSION,
    calculate_attributes,
    rarity_for,
)

DEFAULT_SEASON = "2025/26"


@dataclass(slots=True)
class SyncReport:
    job_id: str
    provider: str
    processed: int = 0
    created: int = 0
    updated: int = 0
    failed: int = 0
    ambiguous: int = 0
    errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "job_id": self.job_id,
            "provider": self.provider,
            "processed": self.processed,
            "created": self.created,
            "updated": self.updated,
            "failed": self.failed,
            "ambiguous": self.ambiguous,
            "errors": self.errors[:20],
        }


def _age_ok(record: PlayerRecord) -> bool:
    return bool(record.full_name.strip())


async def _upsert_attributes(
    db: AsyncSession, player: PlayerCatalog, record: PlayerRecord
) -> None:
    existing = await db.scalar(
        select(PlayerAttribute).where(
            PlayerAttribute.player_id == player.id,
            PlayerAttribute.attribute_version == player.attribute_version,
        )
    )
    if existing is not None:
        return
    values = calculate_attributes(record)
    db.add(
        PlayerAttribute(
            player_id=player.id,
            attribute_version=player.attribute_version,
            overall_rating=values["overall_rating"],
            pace=values["pace"],
            shooting=values["shooting"],
            passing=values["passing"],
            dribbling=values["dribbling"],
            defending=values["defending"],
            physical=values["physical"],
            goalkeeper_diving=values.get("goalkeeper_diving"),
            goalkeeper_handling=values.get("goalkeeper_handling"),
            goalkeeper_kicking=values.get("goalkeeper_kicking"),
            goalkeeper_reflexes=values.get("goalkeeper_reflexes"),
            goalkeeper_speed=values.get("goalkeeper_speed"),
            goalkeeper_positioning=values.get("goalkeeper_positioning"),
            calculation_source=FORMULA_VERSION,
        )
    )


async def _ensure_base_card(
    db: AsyncSession, player: PlayerCatalog, record: PlayerRecord
) -> None:
    existing = await db.scalar(
        select(PlayerCard).where(
            PlayerCard.player_id == player.id,
            PlayerCard.season == DEFAULT_SEASON,
            PlayerCard.card_design == "base",
        )
    )
    if existing is not None:
        return
    values = calculate_attributes(record)
    rarity = rarity_for(values["overall_rating"])
    db.add(
        PlayerCard(
            player_id=player.id,
            card_name=f"{player.full_name} Base",
            position=player.primary_position,
            rarity=rarity,
            overall_rating=values["overall_rating"],
            pace=values["pace"],
            shooting=values["shooting"],
            passing=values["passing"],
            dribbling=values["dribbling"],
            defending=values["defending"],
            physical=values["physical"],
            card_design="base",
            season=DEFAULT_SEASON,
            is_active=True,
        )
    )


def _apply_record(player: PlayerCatalog, record: PlayerRecord) -> None:
    player.full_name = record.full_name
    player.short_name = record.short_name or player.short_name
    player.nationality = record.nationality or player.nationality
    player.primary_position = record.primary_position
    player.secondary_positions = record.secondary_positions or player.secondary_positions
    player.current_club = record.current_club or player.current_club
    player.league = record.league or player.league
    player.birth_date = record.birth_date or player.birth_date
    player.height_cm = record.height_cm or player.height_cm
    player.preferred_foot = record.preferred_foot or player.preferred_foot
    player.gender = record.gender or player.gender
    player.photo_url = record.photo_url or player.photo_url
    player.data_provider = record.provider
    player.last_synced_at = datetime.now(UTC)
    player.external_ids = {
        **(player.external_ids or {}),
        record.provider: record.external_id,
    }


async def sync_players(
    db: AsyncSession,
    importer: BasePlayerImporter,
    *,
    pages: int = 1,
    league: str | None = None,
    season: int | None = None,
    create_cards: bool = True,
    job: DataImportJob | None = None,
) -> SyncReport:
    if job is None:
        job = DataImportJob(
            provider=importer.provider,
            import_type="players",
            status="RUNNING",
            started_at=datetime.now(UTC),
        )
        db.add(job)
    else:
        job.status = "RUNNING"
        job.started_at = datetime.now(UTC)
        db.add(job)
    await db.commit()
    await db.refresh(job)

    report = SyncReport(job_id=str(job.id), provider=importer.provider)

    players = list((await db.execute(select(PlayerCatalog))).scalars().all())
    by_external: dict[tuple[str, str], PlayerCatalog] = {}
    for catalog_player in players:
        for provider, external_id in (catalog_player.external_ids or {}).items():
            by_external[(provider, external_id)] = catalog_player

    try:
        for page in range(1, pages + 1):
            records = await importer.fetch_players(
                page=page, league=league, season=season
            )
            if not records:
                break
            for record in records:
                report.processed += 1
                if not _age_ok(record):
                    report.failed += 1
                    report.errors.append("empty player name")
                    continue

                key = (record.provider, record.external_id)
                player = by_external.get(key)
                created_new = False
                if player is None:
                    candidate = find_candidate(record, players)
                    if is_ambiguous(candidate):
                        report.ambiguous += 1
                        report.errors.append(
                            f"ambiguous match: {record.full_name} "
                            f"({candidate.score:.2f})"
                            if candidate
                            else f"ambiguous match: {record.full_name}"
                        )
                        continue
                    if candidate is not None and candidate.score >= 0.85:
                        player = candidate.player
                    else:
                        player = PlayerCatalog(
                            external_id=record.external_id,
                            full_name=record.full_name,
                            short_name=record.short_name,
                            nationality=record.nationality,
                            primary_position=record.primary_position,
                            secondary_positions=record.secondary_positions,
                            current_club=record.current_club,
                            league=record.league,
                            birth_date=record.birth_date,
                            height_cm=record.height_cm,
                            preferred_foot=record.preferred_foot,
                            gender=record.gender,
                            photo_url=record.photo_url,
                            data_provider=record.provider,
                            data_status="ACTIVE",
                            external_ids={record.provider: record.external_id},
                            last_synced_at=datetime.now(UTC),
                            is_active=True,
                        )
                        db.add(player)
                        await db.flush()
                        players.append(player)
                        report.created += 1
                        created_new = True

                if player is not None:
                    _apply_record(player, record)
                    by_external[key] = player
                    if not created_new:
                        report.updated += 1
                    await _upsert_attributes(db, player, record)
                    if create_cards:
                        await _ensure_base_card(db, player, record)

            await db.commit()

        job.status = "COMPLETED"
    except Exception as exc:
        await db.rollback()
        job = await db.get(DataImportJob, job.id)
        if job is not None:
            job.status = "FAILED"
            job.error_log = str(exc)[:4000]
        report.errors.append(str(exc)[:500])
        report.failed += 1
    finally:
        if job is not None:
            job.finished_at = datetime.now(UTC)
            job.records_processed = report.processed
            job.records_created = report.created
            job.records_updated = report.updated
            job.records_failed = report.failed + report.ambiguous
            if report.errors and not job.error_log:
                job.error_log = "; ".join(report.errors[:20])
            db.add(job)
            await db.commit()

    return report
