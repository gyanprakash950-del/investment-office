"""Portfolio and Position models."""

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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.trading import Order, Trade


class PortfolioStatus(str, enum.Enum):
    """Portfolio status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    LIQUIDATING = "liquidating"
    CLOSED = "closed"


class PositionSide(str, enum.Enum):
    """Position side."""

    LONG = "long"
    SHORT = "short"


class Portfolio(Base):
    """Portfolio model representing an investment portfolio."""

    __tablename__ = "portfolios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Ownership
    manager_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    benchmark: Mapped[str | None] = mapped_column(String(50), nullable=True)  # e.g., "NIFTY50"

    # Capital
    initial_capital: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    cash_balance: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    invested_value: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    total_value: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # P&L
    daily_pnl: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    daily_pnl_pct: Mapped[float] = mapped_column(Float, default=0.0)
    total_pnl: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    total_pnl_pct: Mapped[float] = mapped_column(Float, default=0.0)
    unrealized_pnl: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    realized_pnl: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Risk Metrics
    var_95: Mapped[float | None] = mapped_column(Numeric(20, 2), nullable=True)
    var_99: Mapped[float | None] = mapped_column(Numeric(20, 2), nullable=True)
    max_drawdown: Mapped[float] = mapped_column(Float, default=0.0)
    current_drawdown: Mapped[float] = mapped_column(Float, default=0.0)
    sharpe_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    sortino_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    beta: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Constraints
    max_position_size_pct: Mapped[float] = mapped_column(Float, default=10.0)
    max_sector_exposure_pct: Mapped[float] = mapped_column(Float, default=25.0)
    max_leverage: Mapped[float] = mapped_column(Float, default=1.0)
    stop_loss_pct: Mapped[float] = mapped_column(Float, default=5.0)

    # Status
    status: Mapped[PortfolioStatus] = mapped_column(Enum(PortfolioStatus), default=PortfolioStatus.ACTIVE)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    inception_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    manager: Mapped["Agent | None"] = relationship("Agent", backref="managed_portfolios")
    positions: Mapped[list["Position"]] = relationship("Position", back_populates="portfolio", cascade="all, delete-orphan")
    orders: Mapped[list["Order"]] = relationship("Order", back_populates="portfolio", cascade="all, delete-orphan")
    trades: Mapped[list["Trade"]] = relationship("Trade", back_populates="portfolio", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("ix_portfolios_portfolio_id", "portfolio_id"),
        Index("ix_portfolios_manager_status", "manager_id", "status"),
        Index("ix_portfolios_inception", "inception_date"),
        Index("ix_portfolios_status", "status"),
        Index("ix_portfolios_is_active", "is_active"),
        CheckConstraint("cash_balance >= 0", name="ck_portfolio_cash_non_negative"),
    )


class Position(Base):
    """Position model representing a holding in a portfolio."""

    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)

    # Instrument
    symbol: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    exchange: Mapped[str] = mapped_column(String(20), default="NSE")
    isin: Mapped[str | None] = mapped_column(String(20), nullable=True)
    sector: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Position Details
    side: Mapped[PositionSide] = mapped_column(Enum(PositionSide), default=PositionSide.LONG, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    avg_entry_price: Mapped[float] = mapped_column(Numeric(20, 4), default=0.0)
    current_price: Mapped[float] = mapped_column(Numeric(20, 4), default=0.0)
    market_value: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # P&L
    unrealized_pnl: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    unrealized_pnl_pct: Mapped[float] = mapped_column(Float, default=0.0)
    realized_pnl: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Cost Basis
    total_cost: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    brokerage_paid: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    taxes_paid: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Risk
    position_var_95: Mapped[float | None] = mapped_column(Numeric(20, 2), nullable=True)
    beta: Mapped[float | None] = mapped_column(Float, nullable=True)
    days_held: Mapped[int] = mapped_column(Integer, default=0)

    # Metadata
    entry_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)

    # Relationships
    portfolio: Mapped["Portfolio"] = relationship("Portfolio", back_populates="positions")

    # Indexes
    __table_args__ = (
        Index("ix_positions_portfolio_id", "portfolio_id"),
        Index("ix_positions_portfolio_symbol", "portfolio_id", "symbol"),
        Index("ix_positions_symbol", "symbol"),
        Index("ix_positions_isin", "isin"),
        Index("ix_positions_sector", "sector"),
        Index("ix_positions_side", "side"),
        CheckConstraint("quantity >= 0", name="ck_position_quantity_non_negative"),
    )
