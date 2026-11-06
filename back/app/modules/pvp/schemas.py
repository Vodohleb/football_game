from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PvpRoomCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    game_code: str = Field(min_length=1, max_length=32)


class PvpRoomJoinRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=4, max_length=16)


class PvpQuickMatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    game_code: str = Field(min_length=1, max_length=32)


class PvpMemberRead(BaseModel):
    user_id: UUID
    username: str
    status: str
    ready: bool
    avatar_url: str | None = None
    rating: int | None = None


class PvpRoomRead(BaseModel):
    id: UUID
    code: str
    game_code: str
    status: str
    host_username: str | None
    members: list[PvpMemberRead]
    match_id: UUID | None
    match_state: dict[str, Any] | None
    created_at: datetime
    expires_at: datetime


class PvpQuickMatchRead(BaseModel):
    matched: bool
    room_id: UUID | None = None
    match_id: UUID | None = None
    opponent_username: str | None = None
    opponent_user_id: UUID | None = None
    opponent_rating: int | None = None
    opponent_avatar_url: str | None = None
    queue_position: int | None = None
    waiting_seconds: int | None = None
    message: str


class PvpActionResult(BaseModel):
    events: list[dict[str, Any]]
    state: dict[str, Any] | None
