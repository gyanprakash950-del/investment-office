"""Market data, signals, news, and macro events models."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.governance import Vote


class SignalType(str, enum.Enum):
    """Signal type."""

    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    STRONG_BUY = "strong_buy"
    STRONG_SELL = "strong_sell"


class SignalStatus(str, enum.Enum):
    """Signal status."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class SignalSource(str, enum.Enum):
    """Signal source."""

    FUNDAMENTAL = "fundamental"
    TECHNICAL = "technical"
    MACRO = "macro"
    QUANT = "quant"
    NEWS = "news"
    INSIDER = "insider"
    ALTERNATIVE = "alternative"


class NewsCategory(str, enum.Enum):
    """News category."""

    EARNINGS = "earnings"
    MERGERS = "mergers"
    REGULATORY = "regulatory"
    MACRO = "macro"
    SECTOR = "sector"
    COMPANY = "company"
    MARKET = "market"
    POLICY = "policy"


class NewsSentiment(str, enum.Enum):
    """News sentiment."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class MacroEventType(str, enum.Enum):
    """Macro event type."""

    CPI = "cpi"
    GDP = "gdp"
    EMPLOYMENT = "employment"
    INTEREST_RATE = "interest_rate"
    PMI = "pmi"
    TRADE_BALANCE = "trade_balance"
    FISCAL = "fiscal"
    MONETARY = "monetary"
    ELECTION = "election"
    GEOPOLITICAL = "geopolitical"


class MarketData(Base):
    """Market data model for storing OHLCV and quote data."""

    __tablename__ = "market_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Instrument
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(20), default="NSE", index=True)
    isin: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)

    # Price Data
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    open_price: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    high_price: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    low_price: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    close_price: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    volume: Mapped[int] = mapped_column(Integer, default=0)
    vwap: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)

    # Quote Data
    bid_price: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    ask_price: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    bid_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ask_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_price: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    last_size: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Change
    change: Mapped[float] = mapped_column(Numeric(20, 4), default=0.0)
    change_pct: Mapped[float] = mapped_column(Float, default=0.0)

    # Technical Indicators (cached)
    sma_20: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    sma_50: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    sma_200: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    ema_12: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    ema_26: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    rsi_14: Mapped[float | None] = mapped_column(Float, nullable=True)
    macd: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    macd_signal: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    macd_histogram: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    bollinger_upper: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    bollinger_lower: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    bollinger_middle: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    atr_14: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)

    # Metadata
    interval: Mapped[str] = mapped_column(String(20), default="1d")  # 1m, 5m, 15m, 1h, 1d
    source: Mapped[str] = mapped_column(String(50), default="yahoo")
    is_adjusted: Mapped[bool] = mapped_column(Boolean, default=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index("ix_market_data_symbol_timestamp", "symbol", "timestamp"),
        Index("ix_market_data_exchange_symbol", "exchange", "symbol"),
        Index("ix_market_data_interval_timestamp", "interval", "timestamp"),
        UniqueConstraint("symbol", "timestamp", "interval", name="uq_market_data_symbol_ts_interval"),
        CheckConstraint("volume >= 0", name="ck_market_volume_non_negative"),
        CheckConstraint("high_price >= low_price", name="ck_market_high_ge_low"),
    )


class Signal(Base):
    """Trading signal model generated by agents."""

    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    signal_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Generator
    agent_id: Mapped[int] = mapped_column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)

    # Instrument
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(20), default="NSE")

    # Signal Details
    signal_type: Mapped[SignalType] = mapped_column(Enum(SignalType), nullable=False, index=True)
    source: Mapped[SignalSource] = mapped_column(Enum(SignalSource), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)  # 0 to 1
    strength: Mapped[float] = mapped_column(Float, default=0.5)  # 0 to 1

    # Price Targets
    target_price: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    stop_loss: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    time_horizon_days: Mapped[int] = mapped_column(Integer, default=30)

    # Reasoning
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_factors: Mapped[list[str]] = mapped_column(JSON, default=list)
    supporting_data: Mapped[dict] = mapped_column(JSON, default=dict)

    # Risk Assessment
    risk_score: Mapped[float] = mapped_column(Float, default=0.5)
    max_position_size_pct: Mapped[float] = mapped_column(Float, default=5.0)

    # Voting & Approval
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=True)
    votes_for: Mapped[int] = mapped_column(Integer, default=0)
    votes_against: Mapped[int] = mapped_column(Integer, default=0)
    vetoed: Mapped[bool] = mapped_column(Boolean, default=False)
    vetoed_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    vetoed_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Status
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, approved, rejected, executed, expired
    executed: Mapped[bool] = mapped_column(Boolean, default=False)
    executed_order_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)

    # Performance Tracking
    price_at_signal: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    price_at_expiry: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    return_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_favorable_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_adverse_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, index=True)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    agent: Mapped["Agent"] = relationship("Agent", foreign_keys=[agent_id], backref="generated_signals")
    vetoed_by_agent: Mapped["Agent | None"] = relationship("Agent", foreign_keys=[vetoed_by])
    votes: Mapped[list["Vote"]] = relationship("Vote", back_populates="signal", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("ix_signals_agent_status", "agent_id", "status"),
        Index("ix_signals_symbol_status", "symbol", "status"),
        Index("ix_signals_type_source", "signal_type", "source"),
        Index("ix_signals_expires", "expires_at"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_signal_confidence_range"),
        CheckConstraint("strength >= 0 AND strength <= 1", name="ck_signal_strength_range"),
    )


class News(Base):
    """News article model."""

    __tablename__ = "news"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    news_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Content
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # Classification
    category: Mapped[NewsCategory] = mapped_column(Enum(NewsCategory), default=NewsCategory.MARKET, index=True)
    sentiment: Mapped[NewsSentiment] = mapped_column(Enum(NewsSentiment), default=NewsSentiment.NEUTRAL, index=True)
    sentiment_score: Mapped[float] = mapped_column(Float, default=0.0)  # -1 to 1
    importance: Mapped[float] = mapped_column(Float, default=0.5)  # 0 to 1

    # Entities
    symbols: Mapped[list[str]] = mapped_column(JSON, default=list)
    sectors: Mapped[list[str]] = mapped_column(JSON, default=list)
    related_agents: Mapped[list[int]] = mapped_column(JSON, default=list)

    # Source
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    author: Mapped[str | None] = mapped_column(String(100), nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    # Processing
    processed: Mapped[bool] = mapped_column(Boolean, default=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    embeddings: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index("ix_news_published_sentiment", "published_at", "sentiment"),
        Index("ix_news_category_published", "category", "published_at"),
        Index("ix_news_symbols", "symbols"),
    )


class MacroEvent(Base):
    """Macro economic event model."""

    __tablename__ = "macro_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Event Details
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    event_type: Mapped[MacroEventType] = mapped_column(Enum(MacroEventType), nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(50), default="India", index=True)
    region: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Schedule
    scheduled_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    actual_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Values
    previous_value: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    forecast_value: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    actual_value: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Impact
    importance: Mapped[float] = mapped_column(Float, default=0.5)  # 0 to 1
    expected_impact: Mapped[str | None] = mapped_column(String(50), nullable=True)  # high, medium, low
    actual_impact: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Market Reaction
    affected_symbols: Mapped[list[str]] = mapped_column(JSON, default=list)
    affected_sectors: Mapped[list[str]] = mapped_column(JSON, default=list)
    market_reaction: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Source
    source: Mapped[str] = mapped_column(String(100), nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index("ix_macro_events_scheduled_type", "scheduled_at", "event_type"),
        Index("ix_macro_events_country_scheduled", "country", "scheduled_at"),
        Index("ix_macro_events_importance", "importance"),
        CheckConstraint("importance >= 0 AND importance <= 1", name="ck_macro_importance_range"),
    )
