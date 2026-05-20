"""Application configuration loaded from environment variables."""

# 1st party imports
from functools import lru_cache
from typing import List

# 3rd party imports
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings for the event processing system."""

    # database settings
    database_url: str = Field(..., env="DATABASE_URL")
    sync_database_url: str = Field(..., env="SYNC_DATABASE_URL")

    # redis settings
    redis_url: str = Field(..., env="REDIS_URL")

    # webhook settings
    webhook_secret: str = Field(..., env="WEBHOOK_SECRET")
    webhook_base_url: str = Field(..., env="WEBHOOK_BASE_URL")

    # other settings
    max_retry_count: int = 3
    replay_max_age_seconds: int = Field(..., env="REPLAY_MAX_AGE_SECONDS")
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Return the cached Settings singleton."""
    return Settings()
