"""Application settings, read from environment variables (never hardcoded)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AI Fashion Founder API"
    app_version: str = "0.2.0"
    environment: str = "development"

    # Comma-separated list of allowed browser origins, e.g. "http://localhost:3000".
    cors_origins: str = "http://localhost:3000"

    # No defaults on purpose: credentials must come from the environment.
    database_url: str | None = None
    redis_url: str | None = None
    jwt_secret: str | None = None
    jwt_expire_minutes: int = 60 * 24

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
