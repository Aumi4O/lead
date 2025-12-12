from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    mastodon_base_url: Optional[str] = None
    mastodon_access_token: Optional[str] = None
    bsky_handle: Optional[str] = None
    bsky_password: Optional[str] = None
    youtube_api_key: Optional[str] = None
    landing_url: Optional[str] = None
    database_url: str = "sqlite:///data/lead_agent.db"
    secret_key: str = "change_me"
    port: int = 8080
    ollama_base_url: Optional[str] = None
    ollama_model: Optional[str] = None
    auto_reply_enabled: bool = False
    personalized_agent_db: str = "sqlite:///data/personalized_agent.db"
    sentry_dsn: Optional[str] = None
    otel_exporter_otlp_endpoint: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache()
def get_settings() -> Settings:
    return Settings()

