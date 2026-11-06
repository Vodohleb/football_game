from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class WalletRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    balance: int


class WalletDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    balance: int
    updated_at: datetime


class WalletTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    amount: int
    balance_after: int
    type: str
    reference_id: UUID | None
    description: str | None
    created_at: datetime


class XpProgressRead(BaseModel):
    level: int
    xp: int
    current_level_xp: int
    next_level_xp: int | None
    xp_to_next_level: int
    progress_percent: float
    max_level: int
