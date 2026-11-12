from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

RoleValue = Literal["user", "admin", "superadmin"]
StatusValue = Literal["active", "blocked", "deleted"]


class AdminUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    username: str
    role: str
    status: str
    email_verified: bool
    created_at: datetime
    last_login_at: datetime | None


class AdminUserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: RoleValue | None = None
    status: StatusValue | None = None
    email_verified: bool | None = None


class EconomyAdjustRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    amount: int
    reason: str = Field(min_length=3, max_length=255)
    idempotency_key: str | None = Field(default=None, max_length=120)

    @field_validator("amount")
    @classmethod
    def _amount_non_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("Amount must not be zero")
        return value


class AdminTransactionRead(BaseModel):
    id: UUID
    user_id: UUID
    username: str
    email: str
    amount: int
    balance_after: int
    type: str
    description: str | None
    created_at: datetime


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    admin_user_id: UUID | None
    admin_username: str | None = None
    action: str
    entity_type: str | None
    entity_id: str | None
    details: dict[str, Any]
    created_at: datetime


class AntiCheatEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None
    username: str | None = None
    event_type: str
    severity: str
    details: dict[str, Any]
    resolved: bool
    created_at: datetime


class AnalyticsOverview(BaseModel):
    users_total: int
    users_active: int
    users_blocked: int
    new_users_today: int
    game_sessions_total: int
    games_completed: int
    active_sessions: int
    pvp_matches_finished: int
    packs_opened_total: int
    coins_total: int
    anti_cheat_events_total: int
    anti_cheat_events_unresolved: int


class AppSettingUpsertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: Any
    description: str | None = None


class AppSettingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    value: Any
    description: str | None
    updated_by: UUID | None
    updated_at: datetime


class ContentVersionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_type: str = Field(min_length=1, max_length=32)
    version: str = Field(min_length=1, max_length=32)
    notes: str | None = None


class ContentVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    content_type: str
    version: str
    notes: str | None
    created_by: UUID | None
    created_at: datetime


class DailyRewardUpsertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    coins: int = Field(ge=0)
    xp: int = Field(ge=0)
    is_active: bool = True


class DailyRewardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    day_number: int
    coins: int
    xp: int
    is_active: bool


class AdminCareerEntryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    team_name: str = Field(min_length=1, max_length=128)
    team_type: Literal["club", "national"] = "club"
    league: str | None = Field(default=None, max_length=128)
    country: str | None = Field(default=None, max_length=64)
    position: str | None = Field(default=None, max_length=8)
    start_year: int | None = Field(default=None, ge=1900, le=2100)
    end_year: int | None = Field(default=None, ge=1900, le=2100)
    is_active: bool = True


class AdminCareerEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    player_id: UUID
    team_name: str
    team_type: str
    league: str | None
    country: str | None
    position: str | None
    start_date: date | None
    end_date: date | None
    source: str
    is_active: bool


class AdminPlayerCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_id: str | None = Field(default=None, max_length=64)
    full_name: str = Field(min_length=1, max_length=255)
    short_name: str = Field(min_length=1, max_length=128)
    first_name: str | None = Field(default=None, max_length=128)
    last_name: str | None = Field(default=None, max_length=128)
    alternative_names: list[str] = Field(default_factory=list)
    nationality: str = Field(min_length=1, max_length=64)
    birth_date: date | None = None
    primary_position: str = Field(min_length=1, max_length=8)
    secondary_positions: list[str] = Field(default_factory=list)
    current_club: str = Field(min_length=1, max_length=128)
    league: str = Field(min_length=1, max_length=128)
    photo_url: str | None = None
    photo_source: str | None = Field(default=None, max_length=255)
    career_start_year: int | None = Field(default=None, ge=1900, le=2100)
    career_end_year: int | None = Field(default=None, ge=1900, le=2100)
    is_retired: bool = False
    popularity_level: int = Field(default=3, ge=1, le=5)
    achievements: list[str] = Field(default_factory=list)
    quiz_enabled: bool = False
    is_active: bool = True
    career_entries: list[AdminCareerEntryInput] | None = None


class AdminPlayerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_id: str | None = Field(default=None, max_length=64)
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    short_name: str | None = Field(default=None, min_length=1, max_length=128)
    first_name: str | None = Field(default=None, max_length=128)
    last_name: str | None = Field(default=None, max_length=128)
    alternative_names: list[str] | None = None
    nationality: str | None = Field(default=None, min_length=1, max_length=64)
    birth_date: date | None = None
    primary_position: str | None = Field(default=None, min_length=1, max_length=8)
    secondary_positions: list[str] | None = None
    current_club: str | None = Field(default=None, min_length=1, max_length=128)
    league: str | None = Field(default=None, min_length=1, max_length=128)
    photo_url: str | None = None
    photo_source: str | None = Field(default=None, max_length=255)
    career_start_year: int | None = Field(default=None, ge=1900, le=2100)
    career_end_year: int | None = Field(default=None, ge=1900, le=2100)
    is_retired: bool | None = None
    popularity_level: int | None = Field(default=None, ge=1, le=5)
    achievements: list[str] | None = None
    quiz_enabled: bool | None = None
    is_active: bool | None = None
    career_entries: list[AdminCareerEntryInput] | None = None


class AdminPlayerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    external_id: str | None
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
    is_active: bool
    created_at: datetime


class AdminCardCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    player_id: UUID
    card_name: str = Field(min_length=1, max_length=128)
    position: str | None = Field(default=None, max_length=8)
    rarity: Literal["common", "rare", "special", "world_class", "icon", "legend"]
    overall_rating: int = Field(ge=0, le=99)
    pace: int = Field(ge=0, le=99)
    shooting: int = Field(ge=0, le=99)
    passing: int = Field(ge=0, le=99)
    dribbling: int = Field(ge=0, le=99)
    defending: int = Field(ge=0, le=99)
    physical: int = Field(ge=0, le=99)
    card_design: str | None = Field(default=None, max_length=32)
    season: str | None = Field(default=None, max_length=16)
    special_name: str | None = Field(default=None, max_length=128)
    card_version: int = Field(default=1, ge=1)
    release_date: date | None = None
    is_active: bool = True


class AdminCardUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    card_name: str | None = Field(default=None, min_length=1, max_length=128)
    position: str | None = Field(default=None, max_length=8)
    rarity: (
        Literal["common", "rare", "special", "world_class", "icon", "legend"]
        | None
    ) = None
    overall_rating: int | None = Field(default=None, ge=0, le=99)
    pace: int | None = Field(default=None, ge=0, le=99)
    shooting: int | None = Field(default=None, ge=0, le=99)
    passing: int | None = Field(default=None, ge=0, le=99)
    dribbling: int | None = Field(default=None, ge=0, le=99)
    defending: int | None = Field(default=None, ge=0, le=99)
    physical: int | None = Field(default=None, ge=0, le=99)
    card_design: str | None = Field(default=None, max_length=32)
    season: str | None = Field(default=None, max_length=16)
    special_name: str | None = Field(default=None, max_length=128)
    card_version: int | None = Field(default=None, ge=1)
    release_date: date | None = None
    is_active: bool | None = None


class AdminCardRead(BaseModel):
    id: UUID
    player_id: UUID
    player_name: str
    card_name: str
    position: str | None
    rarity: str
    overall_rating: int
    pace: int
    shooting: int
    passing: int
    dribbling: int
    defending: int
    physical: int
    card_design: str | None
    season: str | None
    special_name: str | None = None
    card_version: int = 1
    release_date: date | None = None
    club_name: str | None = None
    league_name: str | None = None
    nationality_name: str | None = None
    is_active: bool
    created_at: datetime


class AdminPackProbabilityInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rarity: Literal["common", "rare", "special", "world_class", "icon", "legend"]
    probability: float = Field(gt=0, le=100)
    guaranteed: bool = False
    min_rating: int | None = Field(default=None, ge=0, le=99)
    max_rating: int | None = Field(default=None, ge=0, le=99)


class AdminPackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=128)
    description: str | None = None
    price: int = Field(ge=0)
    cards_count: int = Field(gt=0)
    image_url: str | None = None
    category: str = Field(default="standard", max_length=32)
    min_rarity: Literal[
        "common", "rare", "special", "world_class", "icon", "legend"
    ] | None = None
    special_names: list[str] | None = None
    purchase_limit_per_user: int | None = Field(default=None, ge=1)
    purchase_limit_period: Literal["daily", "weekly", "lifetime"] | None = None
    walkout_min_rarity: Literal[
        "common", "rare", "special", "world_class", "icon", "legend"
    ] | None = None
    walkout_min_overall: int | None = Field(default=None, ge=0, le=99)
    is_active: bool = True
    available_from: datetime | None = None
    available_to: datetime | None = None


class AdminPackUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=128)
    description: str | None = None
    price: int | None = Field(default=None, ge=0)
    cards_count: int | None = Field(default=None, gt=0)
    image_url: str | None = None
    category: str | None = Field(default=None, max_length=32)
    min_rarity: Literal[
        "common", "rare", "special", "world_class", "icon", "legend"
    ] | None = None
    special_names: list[str] | None = None
    purchase_limit_per_user: int | None = Field(default=None, ge=1)
    purchase_limit_period: Literal["daily", "weekly", "lifetime"] | None = None
    walkout_min_rarity: Literal[
        "common", "rare", "special", "world_class", "icon", "legend"
    ] | None = None
    walkout_min_overall: int | None = Field(default=None, ge=0, le=99)
    is_active: bool | None = None
    available_from: datetime | None = None
    available_to: datetime | None = None


class AdminPackProbabilityRead(BaseModel):
    rarity: str
    probability: float
    guaranteed: bool
    min_rating: int | None
    max_rating: int | None


class AdminPackRead(BaseModel):
    id: UUID
    code: str
    name: str
    description: str | None
    price: int
    cards_count: int
    image_url: str | None
    category: str = "standard"
    min_rarity: str | None = None
    special_names: list[str] = []
    purchase_limit_per_user: int | None = None
    purchase_limit_period: str | None = None
    walkout_min_rarity: str | None = None
    walkout_min_overall: int | None = None
    is_active: bool
    available_from: datetime | None
    available_to: datetime | None
    probabilities: list[AdminPackProbabilityRead]


class AdminQuestionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    game_code: str = Field(min_length=1, max_length=32)
    question_data: dict[str, Any]
    correct_answer: Any = None
    difficulty: str | None = Field(default=None, max_length=16)
    is_active: bool = True


class AdminQuestionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_data: dict[str, Any] | None = None
    correct_answer: Any = None
    difficulty: str | None = Field(default=None, max_length=16)
    is_active: bool | None = None


class AdminQuestionRead(BaseModel):
    id: UUID
    game_code: str
    question_data: dict[str, Any]
    correct_answer: Any
    difficulty: str | None
    is_active: bool
    created_at: datetime


class AdminMatchParticipant(BaseModel):
    user_id: UUID
    username: str
    score: int
    result: str | None = None
    rating_delta: int | None = None


class AdminMatchRead(BaseModel):
    id: UUID
    source: Literal["solo", "pvp"]
    game_code: str
    game_name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    winner_username: str | None = None
    participants: list[AdminMatchParticipant] = Field(default_factory=list)


class GamePopularityRead(BaseModel):
    game_code: str
    game_name: str
    sessions: int
    completed: int
    unique_players: int
    average_score: float
    pvp_matches: int
    popularity: int


class UploadRead(BaseModel):
    url: str
    filename: str
    content_type: str
    size: int
