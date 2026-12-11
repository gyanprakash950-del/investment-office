"""Quote model for real-time and historical market data."""

import enum
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, created_at


class QuoteType(str, enum.Enum):
    """Type of quote."""
    REALTIME = "realtime"
    INTRADAY = "intraday"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class Quote(Base):
    """Market quote for a symbol at a point in time."""

    __tablename__ = "quotes"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Foreign key
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("symbols.id"), index=True, nullable=False
    )

    # Quote metadata
    quote_type: Mapped[QuoteType] = mapped_column(
        default=QuoteType.REALTIME, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    source: Mapped[str] = mapped_column(String(50), nullable=False)

    # Price data
    open: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    high: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    low: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    close: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    last: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True, index=True)

    # Volume data
    volume: Mapped[Optional[int]] = mapped_column(nullable=True)
    turnover: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    trades_count: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Bid/Ask
    bid: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    ask: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    bid_size: Mapped[Optional[int]] = mapped_column(nullable=True)
    ask_size: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Change
    change: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    change_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)

    # Additional
    vwap: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    oi: Mapped[Optional[int]] = mapped_column(nullable=True)  # Open interest for derivatives

    # Timestamps
    created_at: Mapped[created_at]

    # Relationships
    symbol: Mapped["Symbol"] = relationship("Symbol", back_populates="quotes", lazy="joined")

    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint("symbol_id", "timestamp", "quote_type", "source", name="uq_quote_unique"),
        Index("ix_quote_symbol_time", "symbol_id", "timestamp"),
        Index("ix_quote_latest", "symbol_id", "quote_type", "timestamp"),
    )

    def __repr__(self) -> str:
        return f"<Quote(symbol_id={self.symbol_id}, time={self.timestamp}, last={self.last})>"