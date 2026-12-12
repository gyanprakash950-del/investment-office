"""Strategy model for trading strategies."""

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
    Numeric,
    JSON,
    CheckConstraint,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.portfolio import Portfolio
    from app.models.trading import Order, Trade
    from app.models.market import Signal


class StrategyType(str, enum.Enum):
    """Strategy type classification."""

    FUNDAMENTAL = "fundamental"
    TECHNICAL = "technical"
    QUANTITATIVE = "quantitative"
    MACRO = "macro"
    EVENT_DRIVEN = "event_driven"
    ARBITRAGE = "arbitrage"
    MARKET_MAKING = "market_making"
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    MOMENTUM = "momentum"
    FACTOR_BASED = "factor_based"
    MULTI_STRATEGY = "multi_strategy"


class StrategyStatus(str, enum.Enum):
    """Strategy status."""

    DRAFT = "draft"
    BACKTESTING = "backtesting"
    PAPER_TRADING = "paper_trading"
    LIVE = "live"
    PAUSED = "paused"
    STOPPED = "stopped"
    ARCHIVED = "archived"


class Strategy(Base):
    """Strategy model for trading strategies."""

    __tablename__ = "strategies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    strategy_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Classification
    strategy_type: Mapped[StrategyType] = mapped_column(Enum(StrategyType), nullable=False, index=True)
    sub_type: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Ownership
    creator_id: Mapped[int] = mapped_column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    owner_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    portfolio_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("portfolios.id", ondelete="SET NULL"), nullable=True)

    # Configuration
    parameters: Mapped[dict] = mapped_column(JSON, default=dict)
    universe: Mapped[list[str]] = mapped_column(JSON, default=list)  # Symbols or criteria
    benchmarks: Mapped[list[str]] = mapped_column(JSON, default=list)

    # Risk Parameters
    max_position_size_pct: Mapped[float] = mapped_column(Float, default=5.0)
    max_sector_exposure_pct: Mapped[float] = mapped_column(Float, default=20.0)
    max_drawdown_pct: Mapped[float] = mapped_column(Float, default=10.0)
    stop_loss_pct: Mapped[float] = mapped_column(Float, default=5.0)
    take_profit_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_leverage: Mapped[float] = mapped_column(Float, default=1.0)
    var_limit_95: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Execution
    default_order_type: Mapped[str] = mapped_column(String(20), default="market")
    default_algorithm: Mapped[str | None] = mapped_column(String(50), nullable=True)
    rebalance_frequency: Mapped[str] = mapped_column(String(20), default="daily")  # daily, weekly, monthly
    min_trade_size: Mapped[float] = mapped_column(Numeric(20, 2), default=1000.0)

    # Status
    status: Mapped[StrategyStatus] = mapped_column(Enum(StrategyStatus), default=StrategyStatus.DRAFT, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    is_systematic: Mapped[bool] = mapped_column(Boolean, default=True)

    # Performance (Live)
    total_pnl: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    daily_pnl: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    total_return_pct: Mapped[float] = mapped_column(Float, default=0.0)
    annualized_return_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    sharpe_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    sortino_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_drawdown: Mapped[float] = mapped_column(Float, default=0.0)
    current_drawdown: Mapped[float] = mapped_column(Float, default=0.0)
    win_rate: Mapped[float] = mapped_column(Float, default=0.0)
    profit_factor: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_trades: Mapped[int] = mapped_column(Integer, default=0)
    winning_trades: Mapped[int] = mapped_column(Integer, default=0)
    losing_trades: Mapped[int] = mapped_column(Integer, default=0)
    avg_win: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    avg_loss: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Performance (Backtest)
    backtest_start_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    backtest_end_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    backtest_total_return_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    backtest_sharpe: Mapped[float | None] = mapped_column(Float, nullable=True)
    backtest_max_drawdown: Mapped[float | None] = mapped_column(Float, nullable=True)
    backtest_win_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    backtest_total_trades: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Capital Allocation
    allocated_capital: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    deployed_capital: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    available_capital: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Metadata
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    version: Mapped[str] = mapped_column(String(20), default="1.0.0")
    config_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)  # For change detection

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deployed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    paused_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    creator: Mapped["Agent"] = relationship("Agent", foreign_keys=[creator_id], backref="created_strategies")
    owner: Mapped["Agent | None"] = relationship("Agent", foreign_keys=[owner_id], backref="owned_strategies")
    portfolio: Mapped["Portfolio | None"] = relationship("Portfolio", backref="strategies")
    orders: Mapped[list["Order"]] = relationship("Order", backref="strategy_rel")
    trades: Mapped[list["Trade"]] = relationship("Trade", backref="strategy_rel")
    signals: Mapped[list["Signal"]] = relationship("Signal", backref="strategy_rel")

    # Indexes
    __table_args__ = (
        Index("ix_strategies_creator_status", "creator_id", "status"),
        Index("ix_strategies_owner_status", "owner_id", "status"),
        Index("ix_strategies_portfolio_status", "portfolio_id", "status"),
        Index("ix_strategies_type_status", "strategy_type", "status"),
        Index("ix_strategies_performance", "total_return_pct"),
        CheckConstraint("max_position_size_pct > 0", name="ck_strategy_max_pos_positive"),
        CheckConstraint("allocated_capital >= 0", name="ck_strategy_capital_non_negative"),
    )