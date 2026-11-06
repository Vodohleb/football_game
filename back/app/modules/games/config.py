from pydantic import BaseModel, ConfigDict, Field


class GameTypeConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    minigame: bool = False
    pvp: bool = False
    time_limit_seconds: int = Field(default=300, ge=10, le=3600)
    max_score: int = Field(default=10000, ge=0)
    daily_attempts: int | None = Field(default=None, ge=1)
    reward_coins: int = Field(default=0, ge=0)
    coins_per_point: float = Field(default=0.0, ge=0)
    max_coins: int | None = Field(default=None, ge=0)
    reward_xp: int = Field(default=0, ge=0)
    xp_per_point: float = Field(default=0.0, ge=0)
    max_xp: int | None = Field(default=None, ge=0)
