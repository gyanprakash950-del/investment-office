"""System configuration model."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import (
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Enum,
    Index,
    Text,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.agent import Agent


class ConfigScope(str, enum.Enum):
    """Configuration scope."""

    GLOBAL = "global"
    AGENT = "agent"
    PORTFOLIO = "portfolio"
    STRATEGY = "strategy"
    MARKET = "market"


class SystemConfig(Base):
    """System configuration model for dynamic settings."""

    __tablename__ = "system_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    config_key: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    scope: Mapped[ConfigScope] = mapped_column(Enum(ConfigScope), default=ConfigScope.GLOBAL, index=True)
    scope_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)  # agent_id, portfolio_id, etc.

    # Value (stored as JSON for flexibility)
    value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(JSON, nullable=True)
    value_type: Mapped[str] = mapped_column(String(20), default="json")  # json, string, int, float, bool

    # Metadata
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False)
    is_readonly: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_restart: Mapped[bool] = mapped_column(Boolean, default=False)

    # Validation
    validation_schema: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    allowed_values: Mapped[list | None] = mapped_column(JSON, nullable=True)
    min_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Versioning
    version: Mapped[int] = mapped_column(Integer, default=1)
    previous_value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(JSON, nullable=True)

    # Change Tracking
    changed_by: Mapped[str | None] = mapped_column(String(50), nullable=True)  # agent_id, user_id, system
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    effective_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Indexes
    __table_args__ = (
        Index("ix_system_configs_scope", "scope", "scope_id"),
        Index("ix_system_configs_key_scope", "config_key", "scope", "scope_id"),
        Index("ix_system_configs_effective", "effective_at"),
        UniqueConstraint("config_key", "scope", "scope_id", name="uq_system_config_key_scope"),
    )


# Default system configurations
DEFAULT_SYSTEM_CONFIGS = [
    # Trading Costs
    {
        "config_key": "brokerage_rate",
        "scope": ConfigScope.GLOBAL,
        "value": 0.0003,
        "value_type": "float",
        "description": "Brokerage rate as percentage of trade value",
        "min_value": 0.0,
        "max_value": 0.01,
    },
    {
        "config_key": "brokerage_min",
        "scope": ConfigScope.GLOBAL,
        "value": 20.0,
        "value_type": "float",
        "description": "Minimum brokerage per trade (INR)",
        "min_value": 0.0,
    },
    {
        "config_key": "stt_delivery_rate",
        "scope": ConfigScope.GLOBAL,
        "value": 0.001,
        "value_type": "float",
        "description": "STT rate for delivery trades",
    },
    {
        "config_key": "stt_intraday_rate",
        "scope": ConfigScope.GLOBAL,
        "value": 0.00025,
        "value_type": "float",
        "description": "STT rate for intraday trades (sell side)",
    },
    {
        "config_key": "exchange_charge_rate",
        "scope": ConfigScope.GLOBAL,
        "value": 0.0000345,
        "value_type": "float",
        "description": "NSE exchange transaction charges",
    },
    {
        "config_key": "sebi_fee_rate",
        "scope": ConfigScope.GLOBAL,
        "value": 0.000001,
        "value_type": "float",
        "description": "SEBI turnover fee",
    },
    {
        "config_key": "stamp_duty_buy_rate",
        "scope": ConfigScope.GLOBAL,
        "value": 0.00015,
        "value_type": "float",
        "description": "Stamp duty on buy trades",
    },
    {
        "config_key": "gst_rate",
        "scope": ConfigScope.GLOBAL,
        "value": 0.18,
        "value_type": "float",
        "description": "GST rate on brokerage + exchange charges",
    },
    {
        "config_key": "dp_charges_sell",
        "scope": ConfigScope.GLOBAL,
        "value": 13.5,
        "value_type": "float",
        "description": "DP charges per sell transaction (INR)",
    },

    # Risk Limits
    {
        "config_key": "max_portfolio_var_95",
        "scope": ConfigScope.GLOBAL,
        "value": 0.05,
        "value_type": "float",
        "description": "Maximum portfolio VaR at 95% confidence",
        "min_value": 0.01,
        "max_value": 0.20,
    },
    {
        "config_key": "max_position_size_pct",
        "scope": ConfigScope.GLOBAL,
        "value": 10.0,
        "value_type": "float",
        "description": "Maximum single position as % of portfolio",
        "min_value": 1.0,
        "max_value": 50.0,
    },
    {
        "config_key": "max_sector_exposure_pct",
        "scope": ConfigScope.GLOBAL,
        "value": 25.0,
        "value_type": "float",
        "description": "Maximum sector exposure as % of portfolio",
        "min_value": 5.0,
        "max_value": 100.0,
    },
    {
        "config_key": "max_leverage",
        "scope": ConfigScope.GLOBAL,
        "value": 1.0,
        "value_type": "float",
        "description": "Maximum portfolio leverage",
        "min_value": 1.0,
        "max_value": 3.0,
    },

    # Agent Performance
    {
        "config_key": "performance_review_interval_days",
        "scope": ConfigScope.GLOBAL,
        "value": 30,
        "value_type": "int",
        "description": "Days between performance reviews",
    },
    {
        "config_key": "min_performance_score",
        "scope": ConfigScope.GLOBAL,
        "value": 50.0,
        "value_type": "float",
        "description": "Minimum performance score before warning",
        "min_value": 0.0,
        "max_value": 100.0,
    },
    {
        "config_key": "probation_threshold_score",
        "scope": ConfigScope.GLOBAL,
        "value": 40.0,
        "value_type": "float",
        "description": "Score below which agent goes on probation",
    },
    {
        "config_key": "termination_threshold_score",
        "scope": ConfigScope.GLOBAL,
        "value": 30.0,
        "value_type": "float",
        "description": "Score below which agent faces termination",
    },
    {
        "config_key": "consecutive_losses_limit",
        "scope": ConfigScope.GLOBAL,
        "value": 5,
        "value_type": "int",
        "description": "Max consecutive losing decisions before review",
    },

    # Voting
    {
        "config_key": "voting_threshold",
        "scope": ConfigScope.GLOBAL,
        "value": 0.5,
        "value_type": "float",
        "description": "Weighted majority threshold for votes",
        "min_value": 0.5,
        "max_value": 1.0,
    },
    {
        "config_key": "veto_override_threshold",
        "scope": ConfigScope.GLOBAL,
        "value": 0.75,
        "value_type": "float",
        "description": "Supermajority needed to override veto",
        "min_value": 0.5,
        "max_value": 1.0,
    },

    # Market Hours
    {
        "config_key": "market_pre_open_start",
        "scope": ConfigScope.GLOBAL,
        "value": "09:00",
        "value_type": "string",
        "description": "Pre-market opening time (IST)",
    },
    {
        "config_key": "market_open",
        "scope": ConfigScope.GLOBAL,
        "value": "09:15",
        "value_type": "string",
        "description": "Market opening time (IST)",
    },
    {
        "config_key": "market_close",
        "scope": ConfigScope.GLOBAL,
        "value": "15:30",
        "value_type": "string",
        "description": "Market closing time (IST)",
    },
    {
        "config_key": "market_post_close",
        "scope": ConfigScope.GLOBAL,
        "value": "16:00",
        "value_type": "string",
        "description": "Post-market closing time (IST)",
    },
    {
        "config_key": "timezone",
        "scope": ConfigScope.GLOBAL,
        "value": "Asia/Kolkata",
        "value_type": "string",
        "description": "System timezone",
    },

    # Data Providers
    {
        "config_key": "primary_data_provider",
        "scope": ConfigScope.GLOBAL,
        "value": "yahoo",
        "value_type": "string",
        "description": "Primary market data provider",
        "allowed_values": ["yahoo", "nse", "alpha_vantage", "twelve_data", "finnhub"],
    },
    {
        "config_key": "quote_frequency_seconds",
        "scope": ConfigScope.GLOBAL,
        "value": 1,
        "value_type": "int",
        "description": "Quote update frequency in seconds",
        "min_value": 1,
        "max_value": 60,
    },
    {
        "config_key": "cache_duration_seconds",
        "scope": ConfigScope.GLOBAL,
        "value": 60,
        "value_type": "int",
        "description": "Data cache duration in seconds",
    },
    {
        "config_key": "rate_limit_requests_per_second",
        "scope": ConfigScope.GLOBAL,
        "value": 5.0,
        "value_type": "float",
        "description": "API rate limit requests per second",
    },

    # Scheduler
    {
        "config_key": "scheduler_timezone",
        "scope": ConfigScope.GLOBAL,
        "value": "Asia/Kolkata",
        "value_type": "string",
        "description": "APScheduler timezone",
    },

    # WebSocket
    {
        "config_key": "ws_heartbeat_interval",
        "scope": ConfigScope.GLOBAL,
        "value": 30,
        "value_type": "int",
        "description": "WebSocket heartbeat interval (seconds)",
    },
    {
        "config_key": "ws_max_connections",
        "scope": ConfigScope.GLOBAL,
        "value": 100,
        "value_type": "int",
        "description": "Maximum WebSocket connections",
    },

    # Performance Pressure
    {
        "config_key": "performance_pressure_enabled",
        "scope": ConfigScope.GLOBAL,
        "value": True,
        "value_type": "bool",
        "description": "Enable performance pressure mechanism",
    },
]