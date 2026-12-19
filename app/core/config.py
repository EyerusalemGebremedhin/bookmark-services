from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Bookmark Service API"
    environment: str = "development"
    debug: bool = False
    database_url: str = "sqlite:///./bookmarks.db"
    max_url_length: int = 2000
    default_page_size: int = 50


@lru_cache
def get_settings() -> Settings:
    return Settings()