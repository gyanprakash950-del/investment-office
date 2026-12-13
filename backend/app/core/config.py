"""Application configuration using Pydantic Settings v2 with YAML override."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with YAML config file support."""

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_nested_delimiter="__",
    )

    # App
    app_name: str = "Investment Office"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: str = "development"

    # Database
    database_url: str = Field(default="sqlite+aiosqlite:///./investment_office.db", validation_alias="DATABASE_URL")
    database_echo: bool = False

    # Security
    secret_key: str = Field(validation_alias="SECRET_KEY")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if not v or len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        return v

    # CORS
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"], validation_alias="CORS_ORIGINS")

    # API Keys (loaded from .env)
    alpha_vantage_api_key: str = Field(default="", validation_alias="ALPHA_VANTAGE_API_KEY")
    newsapi_key: str = Field(default="", validation_alias="NEWSAPI_KEY")
    twelve_data_api_key: str = Field(default="", validation_alias="TWELVE_DATA_API_KEY")
    finnhub_api_key: str = Field(default="", validation_alias="FINNHUB_API_KEY")

    # Telegram
    telegram_bot_token: str = Field(default="", validation_alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str = Field(default="", validation_alias="TELEGRAM_CHAT_ID")
    telegram_allowed_users: list[str] = Field(default_factory=list, validation_alias="TELEGRAM_ALLOWED_USERS")

    # Market Hours (IST)
    market_pre_open_start: str = "09:00"
    market_open: str = "09:15"
    market_close: str = "15:30"
    market_post_close: str = "16:00"
    timezone: str = "Asia/Kolkata"

    # Trading Costs (Indian Market)
    brokerage_rate: float = 0.0003
    brokerage_min: float = 20.0
    stt_delivery_rate: float = 0.001
    stt_intraday_rate: float = 0.00025
    exchange_charge_rate: float = 0.0000345
    sebi_fee_rate: float = 0.000001
    stamp_duty_buy_rate: float = 0.00015
    gst_rate: float = 0.18
    dp_charges_sell: float = 13.5

    # Agent Configuration
    agent_config_path: str = "config/agents.yaml"
    performance_pressure_enabled: bool = True
    performance_review_interval_days: int = 30
    min_performance_score: float = 50.0

    # Data Providers
    primary_data_provider: str = "yahoo"
    quote_frequency_seconds: int = 1
    cache_duration_seconds: int = 60
    rate_limit_requests_per_second: float = 5.0
    rate_limit_burst: int = 10

    # WebSocket
    ws_heartbeat_interval: int = 30
    ws_max_connections: int = 100

    # Scheduler
    scheduler_timezone: str = "Asia/Kolkata"

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"

    # API Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    @field_validator("telegram_allowed_users", mode="before")
    @classmethod
    def parse_allowed_users(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            return [u.strip() for u in v.split(",") if u.strip()]
        return v or []

    def load_yaml_config(self, path: str | None = None) -> dict:
        """Load configuration from YAML file."""
        config_path = Path(path or self.agent_config_path)
        if config_path.exists():
            with open(config_path) as f:
                return yaml.safe_load(f) or {}
        return {}


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
