from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.cards.schemas import CardRead

FormationCode = Literal["4-3-3", "4-2-3-1", "4-4-2", "3-5-2", "4-1-2-1-2"]


class FormationSlotRead(BaseModel):
    slot_id: str
    position: str


class FormationRead(BaseModel):
    code: str
    name: str
    slots: list[FormationSlotRead]


class SquadPlayerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slot_id: str = Field(min_length=1, max_length=8)
    user_card_id: UUID


class SquadPlayersReplaceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    players: list[SquadPlayerInput] = Field(max_length=11)


class SquadSlotUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_card_id: UUID | None = None


class SquadCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64)
    formation: FormationCode
    is_active: bool = False

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Squad name must not be empty")
        return normalized


class SquadUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=64)
    formation: FormationCode | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("Squad name must not be empty")
        return normalized


class SquadPlayerRead(BaseModel):
    id: UUID
    slot_id: str
    position: str
    user_card_id: UUID
    card: CardRead


class SquadRead(BaseModel):
    id: UUID
    name: str
    formation: str
    is_active: bool
    players: list[SquadPlayerRead]
    rating: float
    filled_slots: int
    total_slots: int
    created_at: datetime
    updated_at: datetime


class SquadSummary(BaseModel):
    id: UUID
    name: str
    formation: str
    is_active: bool
    players_count: int
    created_at: datetime
    updated_at: datetime


class SquadRatingRead(BaseModel):
    rating: float
    filled_slots: int
    total_slots: int


class MessageData(BaseModel):
    message: str
