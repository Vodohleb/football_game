from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class QuestItem(BaseModel):
    user_quest_id: UUID
    code: str
    title: str
    description: str | None
    event_type: str
    period: str
    target_value: int
    reward_coins: int
    reward_xp: int
    progress: int
    status: str
    period_key: str
    assigned_at: datetime
    completed_at: datetime | None
    claimed_at: datetime | None


class ClaimData(BaseModel):
    user_quest_id: UUID
    status: str
    coins_earned: int
    xp_earned: int
