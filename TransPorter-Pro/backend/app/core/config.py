"""Environment-backed application configuration for TransPorter Pro."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration loaded strictly from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "TransPorter Pro"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    CORS_ORIGINS: str = "http://localhost:5173"

    DATABASE_URL: str = Field(..., description="PostgreSQL SQLAlchemy connection URL")
    REDIS_URL: str = Field(..., description="Redis connection URL for caching and workers")

    JWT_SECRET_KEY: str = Field(..., description="Secret key used to sign JWT tokens")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    ROUTING_PROVIDER: str = "osrm"
    ROUTING_API_BASE_URL: str = ""
    MAPS_API_KEY: str = ""

    ACTIVE_BRANCH_CODES: str = "BRANCH_NORTH,BRANCH_CENTRAL,BRANCH_SOUTH"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def active_branch_codes_list(self) -> List[str]:
        return [code.strip() for code in self.ACTIVE_BRANCH_CODES.split(",") if code.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance to avoid repeated env parsing."""
    return Settings()
