"""Application configuration loaded from environment variables and .env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App metadata
    app_name: str = "Eng hub API"
    app_version: str = "1.0.0"

    # Gemini LLM settings
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_fallback_model: str = ""

    # Speech-to-Text settings
    stt_provider: Literal["local", "groq"] = "local"
    whisper_model: str = "distil-large-v3"
    groq_api_key: str = ""
    groq_whisper_model: str = "whisper-large-v3-turbo"

    # Database settings (SQLite by default, PostgreSQL-compatible)
    database_url: str = "sqlite:///./eng_hub.db"

    # Storage settings
    storage_dir: str = "./storage"
    max_upload_mb: int = 1024

    # CORS settings (comma-separated origins or "*")
    cors_origins: str = "*"

    @property
    def storage_path(self) -> Path:
        return Path(self.storage_dir).resolve()

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if raw == "*" or not raw:
            return ["*"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
