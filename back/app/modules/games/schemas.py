from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GameTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    description: str | None
    is_active: bool


class GameStartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: str | None = Field(default=None, max_length=32)
    formation: str | None = Field(default=None, max_length=16)
    difficulty: str | None = Field(default=None, max_length=16)
    challenge: str | None = Field(default=None, max_length=32)


class DraftChallengeRead(BaseModel):
    code: str
    title: str
    description: str
    rule: str
    target: Any = None


class DraftHistoryItem(BaseModel):
    session_id: UUID
    mode: str | None
    score: int
    coins_earned: int
    xp_earned: int
    completed_at: datetime
    result_data: dict[str, Any]


class GameSessionStartRead(BaseModel):
    session_id: UUID
    game: GameTypeRead
    mode: str | None
    status: str
    started_at: datetime
    expires_at: datetime
    time_limit_seconds: int
    server_time: datetime
    state: dict[str, Any] | None = None


class GameCompleteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score: int = Field(ge=0)
    result_data: dict[str, Any] | None = None


class GameActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: str = Field(min_length=1, max_length=32)
    payload: dict[str, Any] = Field(default_factory=dict)


class GameResultRead(BaseModel):
    session_id: UUID
    game_code: str
    game_name: str
    status: str
    score: int
    coins_earned: int
    xp_earned: int
    duration_seconds: int
    completed_at: datetime
    result_data: dict[str, Any]
    replayed: bool


class GameActionResponse(BaseModel):
    session_id: UUID
    game_code: str
    status: str
    finished: bool
    message: str | None = None
    state: dict[str, Any] | None = None
    result: GameResultRead | None = None


class MatchHistoryItem(BaseModel):
    id: UUID
    source: str
    game_code: str
    game_name: str
    score: int
    coins_earned: int
    xp_earned: int
    duration_seconds: int | None
    result: str | None = None
    rating_delta: int | None = None
    opponent_username: str | None = None
    played_at: datetime
    mode: str | None = None


class GameStatRead(BaseModel):
    game_code: str
    game_name: str
    games_played: int
    best_score: int
    total_score: int
    average_score: float
    coins_earned: int
    xp_earned: int
    last_played_at: datetime | None = None
    pvp_matches: int = 0
    pvp_wins: int = 0
    pvp_losses: int = 0
    pvp_draws: int = 0
    rating: int | None = None
