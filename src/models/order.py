"""Order model for trade orders."""

import enum
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Optional

from sqlalchemy import DateTime, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, created_at, updated_at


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


class OrderStatus(str, enum.Enum):
    """Order status."""
    PENDING = "pending"
    OPEN = "open"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class TimeInForce(str, enum.Enum):
    """Time in force."""
    DAY = "day"
    GTC = "gtc"
    IOC = "ioc"
    FOK = "fok"


class Order(Base):
    """Trade order."""

    __tablename__ = "orders"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Foreign keys
    symbol_id: Mapped[int] = mapped_column(index=True, nullable=False)
    position_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)
    portfolio_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)

    # Order details
    side: Mapped[OrderSide] = mapped_column(nullable=False)
    order_type: Mapped[OrderType] = mapped_column(default=OrderType.MARKET)
    status: Mapped[OrderStatus] = mapped_column(default=OrderStatus.PENDING, index=True)
    time_in_force: Mapped[TimeInForce] = mapped_column(default=TimeInForce.DAY)

    # Quantity and price
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    filled_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=0)
    remaining_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    limit_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    stop_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    avg_fill_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)

    # Execution
    commission: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    slippage: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)

    # Metadata
    client_order_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, unique=True, index=True)
    exchange_order_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="internal")
    strategy_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    signal_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Timing
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    filled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Timestamps
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]

    # Relationships
    trades: Mapped[list["Trade"]] = relationship(
        "Trade", back_populates="order", lazy="dynamic"
    )

    # Indexes
    __table_args__ = (
        Index("ix_order_portfolio_status", "portfolio_id", "status"),
        Index("ix_order_symbol_status", "symbol_id", "status"),
        Index("ix_order_submitted", "submitted_at"),
    )

    def __repr__(self) -> str:
        return f"<Order(id={self.id}, symbol_id={self.symbol_id}, side={self.side.value}, status={self.status.value})>"