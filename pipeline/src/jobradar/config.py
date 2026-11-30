"""All pipeline settings, loaded from environment variables or the repo-root `.env` file.

Use ``get_settings()`` rather than instantiating ``Settings`` at import time, so that importing
any ``jobradar`` module never requires secrets to be present (tests, ``--help``, CI lint).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# src/jobradar/config.py -> parents: jobradar, src, pipeline, <repo root>
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # In GitHub Actions there is no .env file; values come from the environment.
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Gemini ---
    # DECISION: optional at load time so `--fetch-only` (no LLM calls) runs without Gemini keys;
    # the Gemini client validates these when it is first used.
    gemini_api_key: SecretStr | None = None
    gemini_fast_model: str | None = None
    gemini_smart_model: str | None = None
    # Seconds between request starts, per model. Free tier: Flash-Lite 15 RPM (4 s),
    # Flash 5 RPM (12 s). Check the limits in AI Studio if you change models.
    gemini_call_delay_sec: float = Field(default=4.0, ge=0)
    gemini_smart_call_delay_sec: float = Field(default=12.0, ge=0)
    max_normalize: int = Field(default=40, ge=0)
    max_rerank: int = Field(default=20, ge=0)
    # DECISION: 0.68, not PLAN.md's 0.45. bge-small scores every rule-passing job >= 0.50
    # against the profile (measured median 0.67), so 0.45 filtered nothing. Owner-approved.
    vector_min_similarity: float = Field(default=0.68, ge=0, le=1)

    # --- Supabase ---
    supabase_url: str
    supabase_service_role_key: SecretStr
    # Web-only values; listed so one .env documents everything. The pipeline does not use them.
    next_public_supabase_url: str | None = None
    next_public_supabase_anon_key: str | None = None
    allowed_email: str | None = None

    # DECISION: integrations below are optional so the pipeline can run (e.g. --fetch-only)
    # before every account is set up; each feature is skipped when its credentials are missing.

    # --- Telegram ---
    telegram_bot_token: SecretStr | None = None
    telegram_chat_id: str | None = None

    # --- Adzuna ---
    adzuna_app_id: str | None = None
    adzuna_app_key: SecretStr | None = None
    adzuna_country: str = "in"

    # --- Jooble ---
    jooble_api_key: SecretStr | None = None
    # jooble.org (default) or in.jooble.org; a key only works on the site that issued it.
    jooble_host: str = "jooble.org"

    # --- Langfuse ---
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str = "https://cloud.langfuse.com"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings, loading them on first use."""
    # Required fields are supplied by the environment / .env at runtime, not by the caller.
    return Settings()
