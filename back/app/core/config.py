from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Football Gaming Platform"
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    secret_key: str = "dev-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30
    refresh_cookie_name: str = "refresh_token"
    refresh_cookie_path: str = "/api/v1/auth"

    email_verification_token_expire_hours: int = 24
    password_reset_token_expire_minutes: int = 60
    starting_coins: int = 1000
    starter_card_count: int = 3
    xp_level_coefficient: int = 25
    max_level: int = 100
    level_up_reward_coins: int = 0
    default_rating: int = 1000
    elo_k_factor: int = 32
    leaderboard_cache_ttl_seconds: int = 30
    quest_reset_hour_utc: int = 0
    pvp_round_seconds: int = 45
    anti_cheat_min_game_seconds: int = 2
    expose_auth_tokens: bool = True

    login_rate_limit: int = 10
    login_rate_window_seconds: int = 300
    forgot_rate_limit: int = 5
    forgot_rate_window_seconds: int = 900

    database_url: str = (
        "postgresql+asyncpg://football:football@localhost:5432/football_game"
    )
    redis_url: str = "redis://localhost:6379/0"

    cors_origins: str = "http://localhost:5173"
    allowed_hosts: str = "localhost,127.0.0.1,testserver,backend,nginx"
    global_rate_limit: int = 1200
    global_rate_window_seconds: int = 60
    log_level: str = "INFO"
    max_request_size_bytes: int = 5 * 1024 * 1024
    max_upload_size_bytes: int = 5 * 1024 * 1024
    media_root: str = "media"
    media_url_prefix: str = "/media"
    request_id_header: str = "X-Request-ID"

    # External football data providers. Keys are never exposed to the frontend.
    api_football_key: str | None = None
    api_football_base_url: str = "https://v3.football.api-sports.io"
    sportmonks_key: str | None = None
    sportmonks_base_url: str = "https://api.sportmonks.com/v3/football"
    thesportsdb_key: str | None = None
    thesportsdb_base_url: str = "https://www.thesportsdb.com/api/v1/json"
    player_import_page_size: int = 50

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_hosts_list(self) -> list[str]:
        return [host.strip() for host in self.allowed_hosts.split(",") if host.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @model_validator(mode="after")
    def _validate_production_settings(self) -> "Settings":
        if self.environment == "production":
            if self.secret_key.startswith("dev-"):
                raise ValueError("SECRET_KEY must be set to a strong value in production")
            if self.debug:
                raise ValueError("DEBUG must be disabled in production")
            if self.expose_auth_tokens:
                raise ValueError("EXPOSE_AUTH_TOKENS must be disabled in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
