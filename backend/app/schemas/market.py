"""Market data Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.market import MacroEventType, NewsCategory, NewsSentiment, SignalSource, SignalType


class QuoteResponse(BaseModel):
    """Schema for real-time quote response."""

    model_config = ConfigDict(from_attributes=True)

    symbol: str
    price: float
    bid: float | None
    ask: float | None
    bid_size: int | None
    ask_size: int | None
    volume: int
    change: float
    change_pct: float
    high: float
    low: float
    timestamp: datetime
    provider: str


class MarketDataResponse(BaseModel):
    """Schema for market data response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    symbol: str
    exchange: str
    isin: str | None
    timestamp: datetime
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: int
    vwap: float | None
    bid_price: float | None
    ask_price: float | None
    bid_size: int | None
    ask_size: int | None
    last_price: float | None
    last_size: int | None
    change: float
    change_pct: float
    sma_20: float | None
    sma_50: float | None
    sma_200: float | None
    ema_12: float | None
    ema_26: float | None
    rsi_14: float | None
    macd: float | None
    macd_signal: float | None
    macd_histogram: float | None
    bollinger_upper: float | None
    bollinger_lower: float | None
    bollinger_middle: float | None
    atr_14: float | None
    interval: str
    source: str
    is_adjusted: bool
    created_at: datetime
    updated_at: datetime


class SignalBase(BaseModel):
    """Base signal schema."""

    model_config = ConfigDict(from_attributes=True)

    agent_id: int
    symbol: str = Field(..., min_length=1, max_length=50)
    exchange: str = Field(default="NSE", max_length=20)
    signal_type: SignalType
    source: SignalSource
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    strength: float = Field(default=0.5, ge=0.0, le=1.0)
    target_price: float | None = Field(None, ge=0.0)
    stop_loss: float | None = Field(None, ge=0.0)
    time_horizon_days: int = Field(default=30, ge=1)
    reasoning: str | None = None
    key_factors: list[str] = Field(default_factory=list)
    supporting_data: dict[str, Any] = Field(default_factory=dict)
    risk_score: float = Field(default=0.5, ge=0.0, le=1.0)
    max_position_size_pct: float = Field(default=5.0, ge=0.1, le=100.0)
    requires_approval: bool = True


class SignalCreate(SignalBase):
    """Schema for creating a signal."""
    pass


class SignalUpdate(BaseModel):
    """Schema for updating a signal."""

    model_config = ConfigDict(from_attributes=True)

    signal_type: SignalType | None = None
    confidence: float | None = Field(None, ge=0.0, le=1.0)
    strength: float | None = Field(None, ge=0.0, le=1.0)
    target_price: float | None = Field(None, ge=0.0)
    stop_loss: float | None = Field(None, ge=0.0)
    time_horizon_days: int | None = Field(None, ge=1)
    reasoning: str | None = None
    key_factors: list[str] | None = None
    supporting_data: dict[str, Any] | None = None
    risk_score: float | None = Field(None, ge=0.0, le=1.0)
    max_position_size_pct: float | None = Field(None, ge=0.1, le=100.0)
    status: str | None = Field(None, max_length=20)
    executed: bool | None = None
    executed_order_id: int | None = None


class SignalResponse(SignalBase):
    """Schema for signal response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    signal_id: str
    votes_for: int
    votes_against: int
    vetoed: bool
    vetoed_by: int | None
    vetoed_reason: str | None
    status: str
    executed: bool
    executed_order_id: int | None
    price_at_signal: float | None
    price_at_expiry: float | None
    return_pct: float | None
    max_favorable_pct: float | None
    max_adverse_pct: float | None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    executed_at: datetime | None
    agent_name: str | None = None
    agent_role: str | None = None


class NewsResponse(BaseModel):
    """Schema for news response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    news_id: str
    title: str
    summary: str | None
    content: str | None
    url: str | None
    category: NewsCategory
    sentiment: NewsSentiment
    sentiment_score: float
    importance: float
    symbols: list[str]
    sectors: list[str]
    related_agents: list[int]
    source: str
    author: str | None
    published_at: datetime
    processed: bool
    processed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class MacroEventResponse(BaseModel):
    """Schema for macro event response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: str
    name: str
    event_type: MacroEventType
    country: str
    region: str | None
    scheduled_at: datetime
    actual_at: datetime | None
    previous_value: float | None
    forecast_value: float | None
    actual_value: float | None
    unit: str | None
    importance: float
    expected_impact: str | None
    actual_impact: str | None
    affected_symbols: list[str]
    affected_sectors: list[str]
    market_reaction: dict[str, Any] | None
    source: str
    created_at: datetime
    updated_at: datetime


class TechnicalIndicatorsResponse(BaseModel):
    """Technical indicators response."""

    model_config = ConfigDict(from_attributes=True)

    symbol: str
    timestamp: datetime
    sma_20: float | None
    sma_50: float | None
    sma_200: float | None
    ema_12: float | None
    ema_26: float | None
    rsi_14: float | None
    macd: float | None
    macd_signal: float | None
    macd_histogram: float | None
    bollinger_upper: float | None
    bollinger_lower: float | None
    bollinger_middle: float | None
    atr_14: float | None
    stoch_k: float | None
    stoch_d: float | None
    williams_r: float | None
    cci_20: float | None
    adx_14: float | None
