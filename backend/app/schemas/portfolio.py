"""Portfolio Pydantic schemas."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, ConfigDict
from app.models.portfolio import PortfolioStatus, PositionSide


class PortfolioBase(BaseModel):
    """Base portfolio schema."""

    model_config = ConfigDict(from_attributes=True)

    portfolio_id: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    manager_id: int | None = None
    benchmark: str | None = Field(None, max_length=50)
    initial_capital: float = Field(default=0.0, ge=0.0)
    max_position_size_pct: float = Field(default=10.0, ge=0.1, le=100.0)
    max_sector_exposure_pct: float = Field(default=25.0, ge=0.1, le=100.0)
    max_leverage: float = Field(default=1.0, ge=1.0, le=10.0)
    stop_loss_pct: float = Field(default=5.0, ge=0.1, le=50.0)


class PortfolioCreate(PortfolioBase):
    """Schema for creating a portfolio."""
    pass


class PortfolioUpdate(BaseModel):
    """Schema for updating a portfolio."""

    model_config = ConfigDict(from_attributes=True)

    name: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = None
    manager_id: int | None = None
    benchmark: str | None = Field(None, max_length=50)
    max_position_size_pct: float | None = Field(None, ge=0.1, le=100.0)
    max_sector_exposure_pct: float | None = Field(None, ge=0.1, le=100.0)
    max_leverage: float | None = Field(None, ge=1.0, le=10.0)
    stop_loss_pct: float | None = Field(None, ge=0.1, le=50.0)
    status: PortfolioStatus | None = None
    is_active: bool | None = None


class PortfolioResponse(PortfolioBase):
    """Schema for portfolio response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    cash_balance: float
    invested_value: float
    total_value: float
    daily_pnl: float
    daily_pnl_pct: float
    total_pnl: float
    total_pnl_pct: float
    unrealized_pnl: float
    realized_pnl: float
    var_95: float | None
    var_99: float | None
    max_drawdown: float
    current_drawdown: float
    sharpe_ratio: float | None
    sortino_ratio: float | None
    beta: float | None
    status: PortfolioStatus
    is_active: bool
    created_at: datetime
    updated_at: datetime
    inception_date: datetime
    manager_name: str | None = None
    positions_count: int = 0


class PositionBase(BaseModel):
    """Base position schema."""

    model_config = ConfigDict(from_attributes=True)

    symbol: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=200)
    exchange: str = Field(default="NSE", max_length=20)
    isin: str | None = Field(None, max_length=20)
    sector: str | None = Field(None, max_length=100)
    industry: str | None = Field(None, max_length=100)
    side: PositionSide = PositionSide.LONG
    quantity: int = Field(default=0, ge=0)
    avg_entry_price: float = Field(default=0.0, ge=0.0)
    tags: list[str] = Field(default_factory=list)
    notes: str | None = None


class PositionCreate(PositionBase):
    """Schema for creating a position."""

    portfolio_id: int


class PositionUpdate(BaseModel):
    """Schema for updating a position."""

    model_config = ConfigDict(from_attributes=True)

    name: str | None = Field(None, min_length=1, max_length=200)
    sector: str | None = Field(None, max_length=100)
    industry: str | None = Field(None, max_length=100)
    quantity: int | None = Field(None, ge=0)
    avg_entry_price: float | None = Field(None, ge=0.0)
    current_price: float | None = Field(None, ge=0.0)
    tags: list[str] | None = None
    notes: str | None = None


class PositionResponse(PositionBase):
    """Schema for position response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    portfolio_id: int
    current_price: float
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    realized_pnl: float
    total_cost: float
    brokerage_paid: float
    taxes_paid: float
    position_var_95: float | None
    beta: float | None
    days_held: int
    entry_date: datetime
    last_updated: datetime
    portfolio_name: str | None = None


class PortfolioPerformance(BaseModel):
    """Schema for portfolio performance metrics."""

    model_config = ConfigDict(from_attributes=True)

    portfolio_id: str
    period_days: int
    start_date: datetime
    end_date: datetime
    total_return_pct: float
    daily_return_pct: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    gross_profit: float
    gross_loss: float
    profit_factor: float
    sharpe_ratio: float | None
    sortino_ratio: float | None
    max_drawdown: float
    current_drawdown: float
    var_95: float | None
    var_99: float | None


class PortfolioSummaryResponse(BaseModel):
    """Portfolio summary response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    portfolio_id: str
    name: str
    total_value: float
    cash_balance: float
    invested_value: float
    daily_pnl: float
    daily_pnl_pct: float
    total_pnl: float
    total_pnl_pct: float
    unrealized_pnl: float
    realized_pnl: float
    max_drawdown: float
    current_drawdown: float
    positions_count: int


class PortfolioDetailResponse(PortfolioSummaryResponse):
    """Portfolio detail response with positions."""

    positions: list[PositionResponse] = []