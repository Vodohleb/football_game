from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
)

from app.modules.economy.schemas import WalletRead
from app.modules.profiles.schemas import ProfileRead
from app.utils.validators import validate_username


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    username: str
    role: str
    status: str
    email_verified: bool
    created_at: datetime


class MeData(BaseModel):
    user: UserRead
    profile: ProfileRead | None
    wallet: WalletRead | None


class UserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str | None = Field(default=None, min_length=3, max_length=32)
    display_name: str | None = Field(default=None, max_length=32)
    avatar_url: HttpUrl | None = None

    @field_validator("username")
    @classmethod
    def _validate_username(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_username(value)

    @field_validator("display_name")
    @classmethod
    def _validate_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("Display name must not be empty")
        return normalized


class UserSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    language: str
    theme: str
    email_notifications: bool
    push_notifications: bool
    show_online_status: bool


class UserSettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str | None = Field(default=None, min_length=2, max_length=8)
    theme: Literal["dark", "light", "system"] | None = None
    email_notifications: bool | None = None
    push_notifications: bool | None = None
    show_online_status: bool | None = None

    @field_validator("language")
    @classmethod
    def _normalize_language(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip().lower()


class PublicProfile(BaseModel):
    username: str
    display_name: str | None
    avatar_url: str | None
    level: int
    total_games: int
    wins: int
    losses: int
    win_rate: float
    achievements_count: int
    overall_rating: int | None


class OverallStatistics(BaseModel):
    total_games: int
    wins: int
    losses: int
    win_rate: float
    level: int
    xp: int


class GameStatistics(BaseModel):
    game_code: str
    game_name: str | None = None
    games_played: int
    wins: int
    losses: int
    rating: int | None
    best_score: int = 0
    total_score: int = 0
    average_score: float = 0.0
    coins_earned: int = 0
    xp_earned: int = 0
    last_played_at: datetime | None = None
    pvp_matches: int = 0
    pvp_wins: int = 0
    pvp_losses: int = 0
    pvp_draws: int = 0


class AchievementSummary(BaseModel):
    code: str
    title: str
    unlocked_at: datetime


class UserStatistics(BaseModel):
    username: str
    overall: OverallStatistics
    overall_rating: int | None = None
    games: list[GameStatistics] = Field(default_factory=list)
    achievements: list[AchievementSummary] = Field(default_factory=list)
