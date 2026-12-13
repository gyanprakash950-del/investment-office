"""Strategy Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.strategy import StrategyStatus, StrategyType


class StrategyBase(BaseModel):
    """Base strategy schema."""

    model_config = ConfigDict(from_attributes=True)

    strategy_id: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    strategy_type: StrategyType
    sub_type: str | None = Field(None, max_length=50)
    creator_id: int
    owner_id: int | None = None
    portfolio_id: int | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    universe: list[str] = Field(default_factory=list)
    benchmarks: list[str] = Field(default_factory=list)
    max_position_size_pct: float = Field(default=5.0, ge=0.1, le=100.0)
    max_sector_exposure_pct: float = Field(default=20.0, ge=0.1, le=100.0)
    max_drawdown_pct: float = Field(default=10.0, ge=0.1, le=100.0)
    stop_loss_pct: float = Field(default=5.0, ge=0.1, le=50.0)
    take_profit_pct: float | None = Field(None, ge=0.1)
    max_leverage: float = Field(default=1.0, ge=1.0, le=10.0)
    var_limit_95: float | None = Field(None, ge=0.01, le=1.0)
    default_order_type: str = Field(default="market", max_length=20)
    default_algorithm: str | None = Field(None, max_length=50)
    rebalance_frequency: str = Field(default="daily", max_length=20)
    min_trade_size: float = Field(default=1000.0, ge=0.0)
    tags: list[str] = Field(default_factory=list)
    version: str = Field(default="1.0.0", max_length=20)


class StrategyCreate(StrategyBase):
    """Schema for creating a strategy."""
    pass


class StrategyUpdate(BaseModel):
    """Schema for updating a strategy."""

    model_config = ConfigDict(from_attributes=True)

    name: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = None
    strategy_type: StrategyType | None = None
    sub_type: str | None = Field(None, max_length=50)
    owner_id: int | None = None
    portfolio_id: int | None = None
    parameters: dict[str, Any] | None = None
    universe: list[str] | None = None
    benchmarks: list[str] | None = None
    max_position_size_pct: float | None = Field(None, ge=0.1, le=100.0)
    max_sector_exposure_pct: float | None = Field(None, ge=0.1, le=100.0)
    max_drawdown_pct: float | None = Field(None, ge=0.1, le=100.0)
    stop_loss_pct: float | None = Field(None, ge=0.1, le=50.0)
    take_profit_pct: float | None = Field(None, ge=0.1)
    max_leverage: float | None = Field(None, ge=1.0, le=10.0)
    var_limit_95: float | None = Field(None, ge=0.01, le=1.0)
    default_order_type: str | None = Field(None, max_length=20)
    default_algorithm: str | None = Field(None, max_length=50)
    rebalance_frequency: str | None = Field(None, max_length=20)
    min_trade_size: float | None = Field(None, ge=0.0)
    status: StrategyStatus | None = None
    is_active: bool | None = None
    is_systematic: bool | None = None
    tags: list[str] | None = None
    version: str | None = Field(None, max_length=20)


class StrategyResponse(StrategyBase):
    """Schema for strategy response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    status: StrategyStatus
    is_active: bool
    is_systematic: bool
    total_pnl: float
    daily_pnl: float
    total_return_pct: float
    annualized_return_pct: float | None
    sharpe_ratio: float | None
    sortino_ratio: float | None
    max_drawdown: float
    current_drawdown: float
    win_rate: float
    profit_factor: float | None
    total_trades: int
    winning_trades: int
    losing_trades: int
    avg_win: float
    avg_loss: float
    backtest_start_date: datetime | None
    backtest_end_date: datetime | None
    backtest_total_return_pct: float | None
    backtest_sharpe: float | None
    backtest_max_drawdown: float | None
    backtest_win_rate: float | None
    backtest_total_trades: int | None
    allocated_capital: float
    deployed_capital: float
    available_capital: float
    config_hash: str | None
    created_at: datetime
    updated_at: datetime
    deployed_at: datetime | None
    paused_at: datetime | None
    stopped_at: datetime | None
    creator_name: str | None = None
    owner_name: str | None = None
    portfolio_name: str | None = None
