from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CardPlayer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    short_name: str
    nationality: str
    primary_position: str
    card_position: str | None = None
    current_club: str
    league: str
    photo_url: str | None


class CardRead(BaseModel):
    id: UUID
    player_id: UUID
    player_name: str
    player_full_name: str
    nationality: str
    position: str
    club: str
    league: str
    card_name: str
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
    is_active: bool
    created_at: datetime
    photo_url: str | None = None
    special_name: str | None = None
    card_version: int = 1
    release_date: date | None = None
    nationality_code: str | None = None
    flag_url: str | None = None
    club_short_name: str | None = None
    league_short_name: str | None = None
    club_logo_url: str | None = None
    league_logo_url: str | None = None


class CardDetail(CardRead):
    player: CardPlayer


class UserCardInstance(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    acquired_from: str
    acquired_at: datetime
    is_active: bool


class UserCardRead(BaseModel):
    id: UUID
    card_id: UUID
    acquired_from: str
    acquired_at: datetime
    is_active: bool
    card: CardRead


class CollectionSummary(BaseModel):
    total_cards: int
    unique_cards: int
    duplicate_cards: int
    best_rating: int | None
    average_rating: float | None
    by_rarity: dict[str, int]
    best_card: UserCardRead | None = None


class DuplicateGroup(BaseModel):
    card: CardRead
    count: int
    instances: list[UserCardInstance]


class CardStatComparison(BaseModel):
    stat: str
    label: str
    card_a: int
    card_b: int
    delta: int


class CardComparison(BaseModel):
    card_a: CardRead
    card_b: CardRead
    overall_delta: int
    stat_deltas: list[CardStatComparison]
