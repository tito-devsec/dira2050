"""Runtime settings, read from environment variables (or a local .env file).

Everything Meta- or AI-specific is optional so the whole bot runs locally in
"simulator" mode with the built-in "local" AI provider. Going live means
filling in the META_* and OPENAI_* (or AI_MODULE_*) values — see .env.example.
"""

from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ------------------------------------------------------------------ app
    app_env: Literal["development", "production", "test"] = "development"
    app_name: str = "Sauti 2050"
    public_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"
    timezone: str = "Africa/Dar_es_Salaam"
    data_dir: Path = BASE_DIR / "data"
    secret_key: SecretStr = Field(default_factory=lambda: SecretStr(secrets.token_urlsafe(48)))
    privacy_url: str | None = None  # defaults to {public_base_url}/faragha
    seed_on_startup: bool = True
    seed_demo_poll: bool = True  # start with an active example poll (turn off once real polls exist)
    auto_migrate: bool = True  # apply database migrations at startup
    json_logs: bool = False
    # First admin account, created at startup only if no admin exists yet.
    admin_username: str | None = None
    admin_password: SecretStr | None = None

    # ------------------------------------------------------------- database
    database_url: str = f"sqlite+aiosqlite:///{(BASE_DIR / 'data' / 'sauti.db').as_posix()}"
    db_pool_size: int = 10
    db_echo: bool = False

    # ------------------------------------------------------------ job queue
    # No REDIS_URL -> in-memory queue and the worker runs inside the API process.
    redis_url: str | None = None
    worker_concurrency: int = 64
    run_worker_in_api: bool = True

    # ------------------------------------------------------------- WhatsApp
    whatsapp_mode: Literal["simulator", "meta"] = "simulator"
    meta_api_base: str = "https://graph.facebook.com"
    meta_graph_version: str = "v27.0"
    meta_access_token: SecretStr | None = None
    meta_phone_number_id: str | None = None
    meta_waba_id: str | None = None
    meta_app_secret: SecretStr | None = None
    meta_verify_token: SecretStr | None = None
    verify_webhook_signature: bool = True
    # Messages from these numbers are routed to the simulator even in meta mode.
    simulator_enabled: bool = True

    # ------------------------------------------------------------ AI module
    ai_provider: Literal["local", "openai", "http"] = "local"
    openai_api_key: SecretStr | None = None
    openai_base_url: str | None = None
    openai_model: str = "gpt-6.2-sol"
    openai_fallback_model: str | None = "gpt-6-luna"
    openai_reasoning_effort: str | None = "low"
    openai_max_output_tokens: int = 6000
    openai_embedding_model: str = "text-embedding-3-small"
    openai_moderation_model: str = "omni-moderation-latest"
    openai_timeout_seconds: float = 45.0
    ai_module_url: str | None = None
    ai_module_embed_url: str | None = None
    ai_module_api_key: SecretStr | None = None
    ai_module_timeout_seconds: float = 30.0
    ai_daily_question_limit: int = 40
    retrieval_top_k: int = 6

    # ---------------------------------------------------- human feel (bot)
    humanize: bool = True
    humanize_speed: float = 1.0  # 0 = no delays (tests); 1 = natural; >1 slower
    typing_chars_per_second: float = 26.0
    max_part_chars: int = 520  # a reply longer than this is sent as two messages
    quote_question_in_answer: bool = True
    session_idle_minutes: int = 45
    rate_limit_per_minute: int = 18

    # ------------------------------------------------- web chat (landing page)
    web_chat_enabled: bool = True
    # Sites allowed to call POST /api/chat from the browser, comma-separated ("*" = any site).
    web_chat_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"
    web_chat_per_minute: int = 12  # messages per visitor (IP address)
    web_chat_per_day: int = 200

    # ------------------------------------------------------------ reminders
    reminders_enabled: bool = False
    reminder_template_name: str = "sauti_kura_ya_wiki"
    reminder_template_language: str = "sw"
    reminder_weekday: int = 0  # 0 = Monday
    reminder_hour: int = 10  # local time (Africa/Dar_es_Salaam)
    reminder_rate_per_second: float = 8.0
    poll_min_regional_votes: int = 5  # below this, show national results only

    # ------------------------------------------------------------ retention
    raw_payload_retention_days: int = 30
    message_text_retention_days: int = 180

    @field_validator("public_base_url")
    @classmethod
    def _strip_slash(cls, v: str) -> str:
        return v.rstrip("/")

    # ------------------------------------------------------------- helpers
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def media_dir(self) -> Path:
        return self.data_dir / "media"

    @property
    def privacy_link(self) -> str:
        return self.privacy_url or f"{self.public_base_url}/faragha"

    @property
    def web_chat_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.web_chat_origins.split(",") if o.strip()]

    def secret(self, name: str) -> str | None:
        value = getattr(self, name)
        return value.get_secret_value() if value is not None else None

    def problems(self) -> list[str]:
        """Configuration errors that should stop the app from starting."""
        issues: list[str] = []
        if self.whatsapp_mode == "meta":
            for key in ("meta_access_token", "meta_phone_number_id", "meta_app_secret", "meta_verify_token"):
                if not getattr(self, key):
                    issues.append(f"{key.upper()} is required when WHATSAPP_MODE=meta")
        if self.ai_provider == "openai" and not self.openai_api_key:
            issues.append("OPENAI_API_KEY is required when AI_PROVIDER=openai")
        if self.ai_provider == "http" and not self.ai_module_url:
            issues.append("AI_MODULE_URL is required when AI_PROVIDER=http")
        if self.is_production:
            if "SECRET_KEY" not in _explicit_env_keys():
                issues.append("SECRET_KEY must be set explicitly in production")
            if not self.verify_webhook_signature:
                issues.append("VERIFY_WEBHOOK_SIGNATURE must stay on in production")
        return issues


def _explicit_env_keys() -> set[str]:
    import os

    keys = {k.upper() for k in os.environ}
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                keys.add(line.split("=", 1)[0].strip().upper())
    return keys


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    return settings
