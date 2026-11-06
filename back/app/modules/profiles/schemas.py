from pydantic import BaseModel, ConfigDict


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    display_name: str | None
    avatar_url: str | None
    level: int
    xp: int
    total_games: int
    wins: int
    losses: int
