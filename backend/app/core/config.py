from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "SignalHunt"
    app_env: str = "development"
    app_debug: bool = False
    app_public_url: str = "http://localhost"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"

    # Security
    secret_key: str = Field(default="dev-only-insecure-secret-key-change-me-32bytes")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14
    cors_origins: str = "http://localhost,http://localhost:3000,http://127.0.0.1:3000"

    # Google OAuth 2.0 (optional)
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = ""

    # Database
    database_url: str = "sqlite:///./signalhunt_local.db"

    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # AI Provider (free-first: deterministic works without Ollama or paid APIs)
    ai_provider: str = "deterministic"
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "llama3.2:3b"
    ollama_timeout_seconds: int = 45

    # Collectors
    github_token: str = ""
    crawler_user_agent: str = "SignalHuntBot/1.0 (+https://signalhunt.example/bot)"
    crawler_timeout_seconds: int = 15
    crawler_max_depth: int = 2
    crawler_rate_limit_seconds: float = 2.0

    # Billing & Sample data
    billing_mode: str = "development"
    payment_provider: str = "local_dev"
    pesapal_env: str = "sandbox"
    pesapal_consumer_key: str = ""
    pesapal_consumer_secret: str = ""
    pesapal_ipn_id: str = ""
    pesapal_callback_url: str = ""
    pesapal_ipn_url: str = ""
    allow_sample_data_seed: bool = True

    # Optional SMTP Email Delivery
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@signalhunt.example"
    smtp_use_tls: bool = True

    # Rate limits
    rate_limit_auth_per_minute: int = 20
    rate_limit_api_per_minute: int = 120

    # Configurable Opportunity Scoring Weights (must sum to 1.0)
    weight_frequency: float = 0.20
    weight_growth: float = 0.15
    weight_severity: float = 0.15
    weight_evidence_quality: float = 0.15
    weight_dissatisfaction: float = 0.15
    weight_commercial_intent: float = 0.10
    weight_whitespace: float = 0.10

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def scoring_weights(self) -> dict[str, float]:
        return {
            "frequency": self.weight_frequency,
            "growth": self.weight_growth,
            "severity": self.weight_severity,
            "evidence_quality": self.weight_evidence_quality,
            "dissatisfaction": self.weight_dissatisfaction,
            "commercial_intent": self.weight_commercial_intent,
            "whitespace": self.weight_whitespace,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
