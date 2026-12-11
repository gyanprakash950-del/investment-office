"""Position model for portfolio holdings."""

import enum
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, created_at, updated_at


class PositionSide(str, enum.Enum):
    """Position side."""
    LONG = "long"
    SHORT = "short"


class PositionStatus(str, enum.Enum):
    """Position status."""
    OPEN = "open"
    CLOSED = "closed"
    PARTIAL = "partial"


class Position(Base):
    """Portfolio position."""

    __tablename__ = "positions"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Foreign keys
    symbol_id: Mapped[int] = mapped_column(ForeignKey("symbols.id"), index=True, nullable=False)
    portfolio_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)
    strategy_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)

    # Position details
    side: Mapped[PositionSide] = mapped_column(default=PositionSide.LONG)
    status: Mapped[PositionStatus] = mapped_column(default=PositionStatus.OPEN, index=True)

    # Quantity
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    avg_entry_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    current_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)

    # P&L
    unrealized_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    realized_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    total_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)

    # Cost basis
    total_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    commissions_paid: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    taxes_paid: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)

    # Risk
    stop_loss: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    take_profit: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    max_adverse_excursion: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2), nullable=True)
    max_favorable_excursion: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2), nullable=True)

    # Timing
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Metadata
    entry_signal: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    exit_signal: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Timestamps
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]

    # Relationships
    symbol: Mapped["Symbol"] = relationship("Symbol", back_populates="positions", lazy="joined")
    trades: Mapped[list["Trade"]] = relationship(
        "Trade", back_populates="position", lazy="dynamic"
    )

    # Indexes
    __table_args__ = (
        Index("ix_position_portfolio_status", "portfolio_id", "status"),
        Index("ix_position_symbol_status", "symbol_id", "status"),
        Index("ix_position_strategy", "strategy_id"),
    )

    def __repr__(self) -> str:
        return f"<Position(id={self.id}, symbol_id={self.symbol_id}, qty={self.quantity}, side={self.side.value})>"