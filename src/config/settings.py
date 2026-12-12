# Configuration Management
# Single source of truth for all settings

from pathlib import Path
from functools import lru_cache
from typing import Any, Dict, List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
import yaml


class AgentConfig(BaseSettings):
    """Agent-specific configuration"""
    model: str = "claude-sonnet-5-5"
    temperature: float = 0.3
    max_tokens: int = 4096
    timeout: int = 30


class DatabaseConfig(BaseSettings):
    """Database configuration"""
    url: str = "sqlite+aiosqlite:///data/investment_office.db"
    echo: bool = False
    pool_size: int = 5
    max_overflow: int = 10


class TradingConfig(BaseSettings):
    """Trading parameters"""
    initial_capital: float = 1_000_000
    max_position_size: float = 0.10
    max_sector_exposure: float = 0.30
    max_daily_loss: float = 0.02
    max_drawdown: float = 0.15
    base_currency: str = "INR"

    # Slippage and cost parameters
    market_order_slippage: float = 0.0005  # 0.05%
    min_brokerage: float = 20.0  # Minimum ₹20 brokerage
    brokerage_rate: float = 0.0003  # 0.03%
    stt_equity_delivery: float = 0.001
    stt_equity_intraday: float = 0.00025
    stt_futures: float = 0.0001
    stt_options: float = 0.0005
    exchange_txn_charge: float = 0.0000345
    sebi_turnover_fee: float = 0.000001
    stamp_duty: float = 0.00015
    gst: float = 0.18
    dp_charges: float = 13.5


class SchedulerConfig(BaseSettings):
    """Scheduler configuration"""
    market_hours_start: str = "09:15"
    market_hours_end: str = "15:30"
    timezone: str = "Asia/Kolkata"
    run_24_7: bool = True


class WebConfig(BaseSettings):
    """Web dashboard configuration"""
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False


class APIKeys(BaseSettings):
    """External API keys (loaded from .env)"""
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    alpha_vantage_key: Optional[str] = None
    newsapi_key: Optional[str] = None
    twelve_data_key: Optional[str] = None
    finnhub_key: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


class Settings(BaseSettings):
    """Main application settings"""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    environment: str = "development"
    log_level: str = "INFO"
    log_file: str = "logs/investment_office.log"

    database: DatabaseConfig = DatabaseConfig()
    trading: TradingConfig = TradingConfig()
    scheduler: SchedulerConfig = SchedulerConfig()
    web: WebConfig = WebConfig()
    api_keys: APIKeys = APIKeys()

    # Alias for backward compatibility
    @property
    def telegram(self):
        return self.api_keys

    agents: Dict[str, AgentConfig] = Field(default_factory=dict)
    debate_rounds: int = 3
    consensus_threshold: float = 0.66
    ceo_veto_power: bool = True


def load_yaml_config(path: Path) -> Dict[str, Any]:
    """Load YAML configuration file"""
    if not path.exists():
        return {}
    with open(path, "r") as f:
        return yaml.safe_load(f) or {}


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance"""
    settings = Settings()

    agents_yaml = load_yaml_config(Path("config/agents.yaml"))
    if agents_yaml and "agents" in agents_yaml:
        for agent_id, agent_data in agents_yaml["agents"].items():
            settings.agents[agent_id] = AgentConfig(
                model=agent_data.get("model", "claude-sonnet-5-5"),
                temperature=agent_data.get("temperature", 0.3)
            )

    trading_yaml = load_yaml_config(Path("config/trading_rules.yaml"))
    if trading_yaml and "trading_rules" in trading_yaml:
        tr = trading_yaml["trading_rules"]
        if "capital" in tr:
            settings.trading.initial_capital = tr["capital"].get("initial", 1_000_000)
        if "position_sizing" in tr:
            ps = tr["position_sizing"]
            settings.trading.max_position_size = ps.get("max_single_position", 0.10)
            settings.trading.max_sector_exposure = ps.get("max_sector_exposure", 0.30)
        if "risk_limits" in tr:
            rl = tr["risk_limits"]
            settings.trading.max_daily_loss = rl.get("daily_loss_limit", 0.02)
            settings.trading.max_drawdown = rl.get("max_drawdown", 0.15)

    return settings


settings = get_settings()