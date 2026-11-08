from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.modules.cards.schemas import UserCardRead


class PackProbabilityRead(BaseModel):
    rarity: str
    probability: float
    guaranteed: bool
    min_rating: int | None
    max_rating: int | None


class PackRead(BaseModel):
    id: UUID
    code: str
    name: str
    description: str | None
    price: int
    cards_count: int
    image_url: str | None
    category: str
    min_rarity: str | None
    special_names: list[str] = []
    purchase_limit_per_user: int | None
    purchase_limit_period: str | None
    walkout_min_rarity: str | None
    walkout_min_overall: int | None
    is_active: bool
    available_from: datetime | None
    available_to: datetime | None
    probabilities: list[PackProbabilityRead]


class PackOpenData(BaseModel):
    opening_id: UUID
    pack_id: UUID
    pack_code: str
    pack_name: str
    pack_category: str
    min_rarity: str | None
    coins_spent: int
    balance: int
    cards: list[UserCardRead]
    walkout: bool = False
    walkout_card_id: str | None = None
    walkout_reason: str | None = None
    top_rarity: str | None = None


class PackOpeningRead(BaseModel):
    id: UUID
    pack_id: UUID
    pack_name: str
    coins_spent: int
    balance_after: int
    cards: list[UserCardRead]
    walkout: bool = False
    top_rarity: str | None = None
    created_at: datetime
