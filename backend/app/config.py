from __future__ import annotations

from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração da API. Todas as variáveis podem vir do ambiente ou de um arquivo .env."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "PoLearn API"
    host: str = "0.0.0.0"
    port: int = 3333
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    timezone: str = "America/Sao_Paulo"

    # Infraestrutura
    data_backend: Literal["firestore", "memory"] | None = None
    auth_mode: Literal["firebase", "dev"] | None = None
    seed_on_start: bool | None = None
    log_level: str = "INFO"

    # Firebase Admin
    firebase_project_id: str | None = None
    firebase_service_account_path: str | None = None
    firebase_service_account_json: str | None = None

    # Gemini (nunca exposta no frontend)
    gemini_api_key: str | None = None
    gemini_api_key_2: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    gemini_timeout_seconds: float = 45.0
    gemini_temperature: float = 0.6
    ai_provider: Literal["gemini", "stub"] | None = None
    ai_daily_limit: int = 40
    ai_max_output_tokens: int = 2048

    # Gamificação configurável
    xp_exercise: int = 10
    xp_lesson: int = 30
    xp_review: int = 15
    xp_daily_goal: int = 50
    xp_weekly_challenge: int = 100
    xp_conversation: int = 40
    xp_reading: int = 20
    xp_listening: int = 20
    xp_writing: int = 20
    default_daily_goal: int = 50

    @model_validator(mode="after")
    def _resolve_defaults(self) -> Settings:
        production = self.app_env == "production"
        if production:
            if self.firebase_service_account_json is None and self.auth_mode == "dev":
                raise ValueError("AUTH_MODE=dev não é permitido em produção.")
            self.data_backend = self.data_backend or "firestore"
            self.auth_mode = self.auth_mode or "firebase"
            self.seed_on_start = False if self.seed_on_start is None else self.seed_on_start
            self.ai_provider = self.ai_provider or "gemini"
            if self.auth_mode == "dev" or self.data_backend == "memory":
                raise ValueError("Produção exige AUTH_MODE=firebase e DATA_BACKEND=firestore.")
            if self.ai_provider == "stub":
                raise ValueError("AI_PROVIDER=stub não é permitido em produção.")
            if not self.gemini_api_key:
                raise ValueError("GEMINI_API_KEY é obrigatória em produção.")
        else:
            self.data_backend = self.data_backend or "memory"
            self.auth_mode = self.auth_mode or "dev"
            self.seed_on_start = True if self.seed_on_start is None else self.seed_on_start
            if self.ai_provider is None:
                self.ai_provider = "gemini" if self.gemini_api_key else "stub"
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        value = self.cors_origins.strip()
        if value == "*":
            return ["*"]
        return [item.strip() for item in value.split(",") if item.strip()]

    @property
    def gemini_api_keys(self) -> list[str]:
        keys = [self.gemini_api_key, self.gemini_api_key_2]
        unique: list[str] = []
        for key in keys:
            if key and key not in unique:
                unique.append(key)
        return unique
