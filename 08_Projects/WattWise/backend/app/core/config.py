"""Settings, read from environment variables and then from WattWise/.env."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> WattWise/
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg:///wattwise"
    cors_origins: list[str] = ["http://localhost:5173"]
    model_artifact_dir: Path = PROJECT_ROOT / "artifacts"


@lru_cache
def get_settings() -> Settings:
    return Settings()
