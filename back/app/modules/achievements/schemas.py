from datetime import datetime

from pydantic import BaseModel


class AchievementRead(BaseModel):
    code: str
    title: str
    description: str | None
    icon_url: str | None
    condition_type: str
    condition_value: int
    reward_coins: int
    reward_xp: int


class UserAchievementRead(BaseModel):
    code: str
    title: str
    description: str | None
    icon_url: str | None
    unlocked_at: datetime
    reward_coins: int
    reward_xp: int
