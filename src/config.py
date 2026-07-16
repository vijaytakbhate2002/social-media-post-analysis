"""
config.py
---------
Central application configuration loaded from environment variables / .env file.
All settings are validated at startup via pydantic-settings so misconfiguration
fails fast rather than silently at runtime.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── OpenAI ──────────────────────────────────────────────────────────────
    openai_api_key: str = Field(..., description="OpenAI secret key")
    openai_model: str = Field("gpt-4o-mini", description="OpenAI model to use for LLM analysis")

    # ── Reddit (optional) ───────────────────────────────────────────────────
    reddit_client_id: str = Field("", description="Reddit app client ID")
    reddit_client_secret: str = Field("", description="Reddit app client secret")
    reddit_user_agent: str = Field(
        "social-engagement-analyzer/1.0",
        description="Reddit API user agent string",
    )

    # ── Analysis ────────────────────────────────────────────────────────────
    max_comments: int = Field(500, ge=10, le=5000, description="Maximum comments to fetch per post")


# Singleton – import this everywhere instead of re-instantiating
settings = Settings()
