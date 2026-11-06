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
    is_active: bool
    available_from: datetime | None
    available_to: datetime | None
    probabilities: list[PackProbabilityRead]


class PackOpenData(BaseModel):
    opening_id: UUID
    pack_id: UUID
    pack_name: str
    coins_spent: int
    balance: int
    cards: list[UserCardRead]


class PackOpeningRead(BaseModel):
    id: UUID
    pack_id: UUID
    pack_name: str
    coins_spent: int
    balance_after: int
    cards: list[UserCardRead]
    created_at: datetime
