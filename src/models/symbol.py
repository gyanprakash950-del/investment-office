"""Symbol model for stocks, ETFs, and other instruments."""

import enum
from datetime import datetime
from typing import Annotated, Optional

from sqlalchemy import Enum as SQLEnum, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, created_at, updated_at


class InstrumentType(str, enum.Enum):
    """Type of financial instrument."""
    EQUITY = "equity"
    ETF = "etf"
    INDEX = "index"
    FUTURE = "future"
    OPTION = "option"
    MUTUAL_FUND = "mutual_fund"
    BOND = "bond"
    CURRENCY = "currency"
    CRYPTO = "crypto"


class Exchange(str, enum.Enum):
    """Supported exchanges."""
    NSE = "NSE"
    BSE = "BSE"
    NYSE = "NYSE"
    NASDAQ = "NASDAQ"
    LSE = "LSE"
    HKEX = "HKEX"
    TSE = "TSE"


class Symbol(Base):
    """Financial instrument symbol with metadata."""

    __tablename__ = "symbols"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Symbol identifiers
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    exchange: Mapped[Exchange] = mapped_column(
        SQLEnum(Exchange), nullable=False, index=True
    )
    instrument_type: Mapped[InstrumentType] = mapped_column(
        SQLEnum(InstrumentType), nullable=False, default=InstrumentType.EQUITY
    )

    # Metadata
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    sector: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    industry: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    isin: Mapped[Optional[str]] = mapped_column(String(12), nullable=True, unique=True, index=True)
    cusip: Mapped[Optional[str]] = mapped_column(String(9), nullable=True)

    # Market data
    lot_size: Mapped[int] = mapped_column(default=1)
    tick_size: Mapped[float] = mapped_column(default=0.05)
    face_value: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(default=True, index=True)
    is_tradable: Mapped[bool] = mapped_column(default=True)
    listing_date: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    delisting_date: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    # Additional info
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Timestamps
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]

    # Relationships
    quotes: Mapped[list["Quote"]] = relationship(
        "Quote", back_populates="symbol", lazy="dynamic"
    )
    fundamentals: Mapped[list["Fundamental"]] = relationship(
        "Fundamental", back_populates="symbol", lazy="dynamic"
    )
    positions: Mapped[list["Position"]] = relationship(
        "Position", back_populates="symbol", lazy="dynamic"
    )

    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint("symbol", "exchange", name="uq_symbol_exchange"),
        Index("ix_symbol_sector_active", "sector", "is_active"),
        Index("ix_symbol_lookup", "symbol", "exchange", "instrument_type"),
    )

    def __repr__(self) -> str:
        return f"<Symbol(symbol={self.symbol}, exchange={self.exchange.value}, name={self.name})>"