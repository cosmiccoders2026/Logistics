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

    # Database connection & SQLAlchemy pool hardening
    DATABASE_URL: str = Field(..., description="PostgreSQL SQLAlchemy connection URL")
    DB_POOL_SIZE: int = Field(default=10, ge=1, le=100)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0, le=200)
    DB_POOL_TIMEOUT_SECONDS: int = Field(default=30, ge=1, le=120)
    DB_POOL_RECYCLE_SECONDS: int = Field(default=1800, ge=60, le=86400)
    DB_CONNECT_TIMEOUT_SECONDS: int = Field(default=10, ge=1, le=60)
    DB_STATEMENT_TIMEOUT_MS: int = Field(default=30000, ge=1000, le=300000)
    DB_ECHO_SQL: bool = False
    DB_SSL_MODE: str = Field(
        default="",
        description="Optional libpq sslmode for PostgreSQL (e.g. 'require', 'verify-full')",
    )

    REDIS_URL: str = Field(
        default="",
        description="Optional Redis URL; core CRUD remains available if Redis is unreachable",
    )

    JWT_SECRET_KEY: str = Field(..., min_length=16, description="Secret key used to sign JWT tokens")
    JWT_ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "transporter-pro"
    JWT_AUDIENCE: str = "transporter-pro-api"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=5, le=120)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)

    # Account security, brute-force protection & reset/invite policies
    AUTH_MAX_FAILED_ATTEMPTS: int = Field(default=5, ge=3, le=20)
    AUTH_LOCKOUT_MINUTES: int = Field(default=15, ge=1, le=1440)
    PASSWORD_RESET_EXPIRE_MINUTES: int = Field(default=30, ge=5, le=1440)
    INVITE_TOKEN_EXPIRE_HOURS: int = Field(default=72, ge=1, le=336)
    AUTH_RATE_LIMIT_MAX_REQUESTS: int = Field(default=20, ge=5, le=500)
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=10, le=3600)
    FRONTEND_BASE_URL: str = "http://localhost:5173"

    ROUTING_PROVIDER: str = "osrm"
    ROUTING_API_BASE_URL: str = ""
    MAPS_API_KEY: str = ""

    NOTIFICATION_PROVIDER: str = "log"
    EMAIL_FROM_ADDRESS: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = Field(default=587, ge=1, le=65535)
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True

    ACTIVE_BRANCH_CODES: str = "CHN,MDU,CBE"

    @property
    def has_smtp_configured(self) -> bool:
        return (
            self.NOTIFICATION_PROVIDER.lower() == "smtp"
            and bool(self.SMTP_HOST.strip())
            and bool(self.EMAIL_FROM_ADDRESS.strip())
        )

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.lower().startswith("sqlite")

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        return [origin for origin in origins if origin != "*"]

    @property
    def active_branch_codes_list(self) -> List[str]:
        return [code.strip() for code in self.ACTIVE_BRANCH_CODES.split(",") if code.strip()]

    def model_post_init(self, __context) -> None:
        if self.is_production:
            if self.DEBUG:
                raise ValueError("DEBUG must be false when APP_ENV=production.")
            if self.DB_ECHO_SQL:
                raise ValueError("DB_ECHO_SQL must be false when APP_ENV=production.")
            if self.is_sqlite:
                raise ValueError("SQLite DATABASE_URL is not permitted when APP_ENV=production.")
            if "REPLACE_WITH" in self.JWT_SECRET_KEY.upper() or len(self.JWT_SECRET_KEY) < 32:
                raise ValueError("Production JWT_SECRET_KEY must be a non-placeholder secret of at least 32 characters.")
            if self.DB_SSL_MODE and self.DB_SSL_MODE.lower() == "disable":
                raise ValueError("DB_SSL_MODE='disable' is not permitted when APP_ENV=production.")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance to avoid repeated env parsing."""
    return Settings()
