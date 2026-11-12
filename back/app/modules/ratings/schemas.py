from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SeasonRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    starts_at: datetime
    ends_at: datetime
    is_active: bool


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: UUID
    username: str
    display_name: str | None
    avatar_url: str | None = None
    level: int
    rating: int
    matches_played: int
    wins: int
    losses: int
    draws: int
    win_rate: float


class DailyLeaderboardEntry(BaseModel):
    rank: int
    user_id: UUID
    username: str
    display_name: str | None
    avatar_url: str | None = None
    level: int
    score: int
    completed_at: datetime


class WeeklyLeaderboardEntry(BaseModel):
    rank: int
    user_id: UUID
    username: str
    display_name: str | None
    avatar_url: str | None = None
    level: int
    rating_delta: int
    matches: int


class GameRatingEntry(BaseModel):
    game_code: str
    game_name: str
    rating: int
    rank: int
    matches_played: int
    wins: int
    losses: int
    draws: int


class MyLeaderboard(BaseModel):
    global_rating: int
    global_rank: int
    matches_played: int
    wins: int
    losses: int
    draws: int
    season: SeasonRead | None
    season_rank: int | None
    weekly_delta: int
    weekly_rank: int | None
    games: list[GameRatingEntry]
