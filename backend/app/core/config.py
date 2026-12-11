from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed runtime settings. Secrets are never committed."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="FORGEX_", extra="ignore")

    env: str = "development"
    database_url: str = "sqlite:///./data/forge_x.db"
    evidence_root: Path = Path("./data/evidence")
    max_upload_bytes: int = 100 * 1024 * 1024
    secret_key: str = "development-only-change-me"
    cors_origins: str = "http://localhost:5173"
    token_ttl_minutes: int = 480
    auto_create_schema: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

