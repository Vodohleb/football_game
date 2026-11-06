from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PlayerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    short_name: str
    nationality: str
    birth_date: date | None
    primary_position: str
    secondary_positions: list[str]
    current_club: str
    league: str
    photo_url: str | None
    is_active: bool


class PlayerCareerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    team_name: str
    team_type: str
    league: str | None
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


class PlayerDetail(PlayerRead):
    career: list[PlayerCareerRead]
    facts: list[PlayerFactRead]
