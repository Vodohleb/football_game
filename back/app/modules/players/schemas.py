from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PlayerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    short_name: str
    first_name: str | None = None
    last_name: str | None = None
    alternative_names: list[str] = Field(default_factory=list)
    nationality: str
    birth_date: date | None
    primary_position: str
    secondary_positions: list[str]
    current_club: str
    league: str
    photo_url: str | None
    photo_source: str | None = None
    career_start_year: int | None = None
    career_end_year: int | None = None
    is_retired: bool = False
    popularity_level: int = 3
    achievements: list[str] = Field(default_factory=list)
    quiz_enabled: bool = False
    height_cm: int | None = None
    preferred_foot: str | None = None
    gender: str = "male"
    data_provider: str | None = None
    data_status: str = "ACTIVE"
    external_ids: dict[str, str] = Field(default_factory=dict)
    last_synced_at: datetime | None = None
    attribute_version: int = 1
    is_active: bool


class PlayerCareerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    team_name: str
    team_type: str
    league: str | None
    country: str | None = None
    position: str | None = None
    start_date: date | None
    end_date: date | None
    appearances: int | None
    goals: int | None
    trophies: list[str]
    source: str
    verified_at: date | None


class PlayerFactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fact_type: str
    text: str
    source: str
    source_url: str | None
    verified_at: date | None


class PlayerAttributeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    attribute_version: int
    overall_rating: int
    pace: int
    shooting: int
    passing: int
    dribbling: int
    defending: int
    physical: int
    goalkeeper_diving: int | None
    goalkeeper_handling: int | None
    goalkeeper_kicking: int | None
    goalkeeper_reflexes: int | None
    goalkeeper_speed: int | None
    goalkeeper_positioning: int | None
    calculation_source: str
    created_at: datetime


class PlayerDetail(PlayerRead):
    career: list[PlayerCareerRead]
    facts: list[PlayerFactRead]
    attributes: list[PlayerAttributeRead] = Field(default_factory=list)
