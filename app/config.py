from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "dev"
    database_url: str = "postgresql+psycopg://backspace:backspace@localhost:5432/backspace"

    turnstile_secret: str = ""
    allowed_origins: str = "http://localhost:5173"
    allow_dry_run: bool = False

    rate_limit_hour: str = "5/hour"
    rate_limit_day: str = "20/day"
    body_limit_bytes: int = 32768
    hash_salt: str = ""

    log_level: str = "INFO"

    @property
    def origins(self) -> list[str]:
        return [item.strip() for item in self.allowed_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
