"""Order, Trade, and Algorithm models."""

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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.portfolio import Portfolio


class OrderStatus(str, enum.Enum):
    """Order status."""

    PENDING = "pending"
    OPEN = "open"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class OrderSide(str, enum.Enum):
    """Order side."""

    BUY = "buy"
    SELL = "sell"


class OrderType(str, enum.Enum):
    """Order type."""

    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    TWAP = "twap"
    VWAP = "vwap"
    POV = "pov"
    IS = "implementation_shortfall"


class OrderTimeInForce(str, enum.Enum):
    """Order time in force."""

    DAY = "day"
    GTC = "gtc"  # Good Till Cancelled
    IOC = "ioc"  # Immediate Or Cancel
    FOK = "fok"  # Fill Or Kill
    GTD = "gtd"  # Good Till Date


class TradeStatus(str, enum.Enum):
    """Trade status."""

    EXECUTED = "executed"
    SETTLED = "settled"
    FAILED = "failed"


class AlgorithmType(str, enum.Enum):
    """Execution algorithm type."""

    TWAP = "twap"
    VWAP = "vwap"
    POV = "pov"
    IMPLEMENTATION_SHORTFALL = "implementation_shortfall"
    MARKET = "market"
    LIMIT = "limit"


class OrderAlgorithm(Base):
    """Order execution algorithm configuration."""

    __tablename__ = "order_algorithms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    algorithm_type: Mapped[AlgorithmType] = mapped_column(Enum(AlgorithmType), nullable=False)

    # Parameters (stored as JSON for flexibility)
    parameters: Mapped[dict] = mapped_column(JSON, default=dict)

    # Default parameters by type
    # TWAP: {"duration_minutes": 60, "slice_size_pct": 10, "randomization_pct": 20}
    # VWAP: {"participation_rate": 0.1, "start_time": "09:15", "end_time": "15:30"}
    # POV: {"target_pov": 0.15, "max_pov": 0.25}
    # IS: {"urgency": 0.5, "risk_aversion": 1.0}

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    orders: Mapped[list["Order"]] = relationship("Order", back_populates="algorithm")


class Order(Base):
    """Order model representing a trade order."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Portfolio & Agent
    portfolio_id: Mapped[int] = mapped_column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_id: Mapped[int] = mapped_column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    algorithm_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("order_algorithms.id", ondelete="SET NULL"), nullable=True)

    # Instrument
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(20), default="NSE")
    isin: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # Order Details
    side: Mapped[OrderSide] = mapped_column(Enum(OrderSide), nullable=False)
    order_type: Mapped[OrderType] = mapped_column(Enum(OrderType), default=OrderType.MARKET, nullable=False)
    time_in_force: Mapped[OrderTimeInForce] = mapped_column(Enum(OrderTimeInForce), default=OrderTimeInForce.DAY)

    # Quantities
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    filled_quantity: Mapped[int] = mapped_column(Integer, default=0)
    remaining_quantity: Mapped[int] = mapped_column(Integer, default=0)

    # Prices
    limit_price: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    stop_price: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    avg_fill_price: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)

    # Status
    status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus), default=OrderStatus.PENDING, index=True)

    # Strategy & Reasoning
    strategy_name: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    signal_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("signals.id", ondelete="SET NULL"), nullable=True)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)

    # Cost Estimation (pre-trade)
    estimated_commission: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    estimated_stt: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    estimated_exchange_charges: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    estimated_sebi_fees: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    estimated_stamp_duty: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    estimated_gst: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    estimated_dp_charges: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    estimated_total_cost: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Actual Costs (post-trade)
    actual_commission: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    actual_stt: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    actual_exchange_charges: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    actual_sebi_fees: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    actual_stamp_duty: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    actual_gst: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    actual_dp_charges: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    actual_total_cost: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Execution Details
    exchange_order_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    broker_order_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    parent_order_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)
    slice_number: Mapped[int] = mapped_column(Integer, default=1)
    total_slices: Mapped[int] = mapped_column(Integer, default=1)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    filled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    portfolio: Mapped["Portfolio"] = relationship("Portfolio", back_populates="orders")
    agent: Mapped["Agent"] = relationship("Agent", back_populates="orders")
    algorithm: Mapped["OrderAlgorithm | None"] = relationship("OrderAlgorithm", back_populates="orders")
    trades: Mapped[list["Trade"]] = relationship("Trade", back_populates="order", cascade="all, delete-orphan")
    child_orders: Mapped[list["Order"]] = relationship("Order", backref="parent_order", remote_side=[id])

    # Indexes
    __table_args__ = (
        Index("ix_orders_portfolio_status", "portfolio_id", "status"),
        Index("ix_orders_agent_status", "agent_id", "status"),
        Index("ix_orders_symbol_status", "symbol", "status"),
        Index("ix_orders_strategy_date", "strategy_name", "created_at"),
        CheckConstraint("quantity > 0", name="ck_order_quantity_positive"),
        CheckConstraint("filled_quantity >= 0", name="ck_order_filled_non_negative"),
        CheckConstraint("filled_quantity <= quantity", name="ck_order_filled_not_exceed"),
    )


class Trade(Base):
    """Trade model representing an executed trade."""

    __tablename__ = "trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trade_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # References
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    portfolio_id: Mapped[int] = mapped_column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False, index=True)

    # Instrument
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(20), default="NSE")
    isin: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # Trade Details
    side: Mapped[OrderSide] = mapped_column(Enum(OrderSide), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    gross_value: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Costs Breakdown
    commission: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    stt: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    exchange_charges: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    sebi_fees: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    stamp_duty: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    gst: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    dp_charges: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    total_costs: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Net Values
    net_value: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)

    # Strategy
    strategy_name: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)

    # Execution Details
    exchange_trade_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    broker_trade_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    trade_timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    # Settlement
    settlement_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[TradeStatus] = mapped_column(Enum(TradeStatus), default=TradeStatus.EXECUTED)

    # Metadata
    is_intraday: Mapped[bool] = mapped_column(Boolean, default=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    order: Mapped["Order"] = relationship("Order", back_populates="trades")
    portfolio: Mapped["Portfolio"] = relationship("Portfolio", back_populates="trades")

    # Indexes
    __table_args__ = (
        Index("ix_trades_portfolio_date", "portfolio_id", "trade_timestamp"),
        Index("ix_trades_symbol_date", "symbol", "trade_timestamp"),
        Index("ix_trades_strategy_date", "strategy_name", "trade_timestamp"),
        CheckConstraint("quantity > 0", name="ck_trade_quantity_positive"),
    )