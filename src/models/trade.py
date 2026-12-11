"""Trade model for executed trades."""

import enum
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, created_at


class TradeSide(str, enum.Enum):
    """Trade side."""
    BUY = "buy"
    SELL = "sell"


class Trade(Base):
    """Executed trade."""

    __tablename__ = "trades"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Foreign keys
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True, nullable=False)
    symbol_id: Mapped[int] = mapped_column(ForeignKey("symbols.id"), index=True, nullable=False)
    position_id: Mapped[Optional[int]] = mapped_column(ForeignKey("positions.id"), index=True, nullable=True)
    portfolio_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)

    # Trade details
    side: Mapped[TradeSide] = mapped_column(nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)

    # Costs (Indian market)
    brokerage: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    stt: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    exchange_charge: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    sebi_fee: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    stamp_duty: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    gst: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    dp_charges: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    total_costs: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)

    # Net values
    gross_value: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    net_value: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)

    # Metadata
    exchange_trade_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, unique=True, index=True)
    source: Mapped[str] = mapped_column(String(50), default="paper")
    notes: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Timing
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    # Timestamps
    created_at: Mapped[created_at]

    # Relationships
    order: Mapped["Order"] = relationship("Order", back_populates="trades", lazy="joined")
    position: Mapped[Optional["Position"]] = relationship("Position", back_populates="trades", lazy="joined")

    # Indexes
    __table_args__ = (
        Index("ix_trade_portfolio_time", "portfolio_id", "executed_at"),
        Index("ix_trade_symbol_time", "symbol_id", "executed_at"),
        Index("ix_trade_executed", "executed_at"),
    )

    def __repr__(self) -> str:
        return f"<Trade(id={self.id}, symbol_id={self.symbol_id}, side={self.side.value}, qty={self.quantity}, price={self.price})>"