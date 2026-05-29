from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    gemini_api_key: str
    gemini_model: str = "gemini-2.0-flash"
    database_path: str = "./data/moderator.db"
    page_fetch_timeout_sec: float = 2.0
    auto_publish_min: int = 80
    monitor_min: int = 50
    review_min: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
