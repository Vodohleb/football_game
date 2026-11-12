import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class PlayerCatalog(Base):
    __tablename__ = "player_catalog"
    __table_args__ = (
        CheckConstraint(
            "popularity_level BETWEEN 1 AND 5",
            name="popularity_level_range",
        ),
        Index(
            "ix_player_catalog_secondary_positions",
            "secondary_positions",
            postgresql_using="gin",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    external_id: Mapped[str | None] = mapped_column(
        String(64), unique=True, index=True, nullable=True
    )
    full_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    short_name: Mapped[str] = mapped_column(String(128), nullable=False)
    first_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    alternative_names: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    nationality: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    primary_position: Mapped[str] = mapped_column(
        String(8), index=True, nullable=False
    )
    secondary_positions: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    current_club: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    league: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    photo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    height_cm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    preferred_foot: Mapped[str | None] = mapped_column(String(16), nullable=True)
    career_start_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    career_end_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_retired: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    popularity_level: Mapped[int] = mapped_column(
        Integer, nullable=False, default=3, server_default="3"
    )
    achievements: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    quiz_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
    )
    photo_source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gender: Mapped[str] = mapped_column(
        String(16), nullable=False, default="male", server_default="male"
    )
    data_provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    data_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
    external_ids: Mapped[dict[str, str]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    attribute_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true", index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class PlayerAttribute(Base):
    """Versioned player ratings (EA FC-style OVR/PAC/SHO/PAS/DRI/DEF/PHY).

    Cards keep their own snapshot, so bumping the attribute version never
    mutates cards that were already issued.
    """

    __tablename__ = "player_attributes"
    __table_args__ = (
        UniqueConstraint(
            "player_id", "attribute_version", name="uq_player_attributes_version"
        ),
        CheckConstraint(
            "overall_rating BETWEEN 1 AND 99", name="overall_rating_range"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    player_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("player_catalog.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    attribute_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    overall_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    pace: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    shooting: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    passing: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    dribbling: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    defending: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    physical: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    goalkeeper_diving: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goalkeeper_handling: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goalkeeper_kicking: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goalkeeper_reflexes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goalkeeper_speed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goalkeeper_positioning: Mapped[int | None] = mapped_column(Integer, nullable=True)
    calculation_source: Mapped[str] = mapped_column(
        String(64), nullable=False, default="curated", server_default="curated"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DataImportJob(Base):
    __tablename__ = "data_import_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    import_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PENDING", server_default="PENDING"
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    records_processed: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    records_created: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    records_updated: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    records_failed: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    error_log: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PlayerCareerEntry(Base):
    __tablename__ = "player_career_entries"
    __table_args__ = (
        CheckConstraint(
            "team_type IN ('club', 'national')", name="team_type_valid"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    player_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("player_catalog.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    team_name: Mapped[str] = mapped_column(String(128), nullable=False)
    team_type: Mapped[str] = mapped_column(String(16), nullable=False)
    league: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country: Mapped[str | None] = mapped_column(String(64), nullable=True)
    position: Mapped[str | None] = mapped_column(String(8), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    appearances: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goals: Mapped[int | None] = mapped_column(Integer, nullable=True)
    trophies: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    verified_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class PlayerFact(Base):
    __tablename__ = "player_facts"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    player_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("player_catalog.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    fact_type: Mapped[str] = mapped_column(String(32), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
