"""Macro indicator model for economic data."""

import enum
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Optional

from sqlalchemy import Date, DateTime, Enum as SQLEnum, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, created_at


class MacroFrequency(str, enum.Enum):
    """Macro indicator frequency."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUAL = "annual"
    IRREGULAR = "irregular"


class MacroCategory(str, enum.Enum):
    """Macro indicator category."""
    INTEREST_RATES = "interest_rates"
    INFLATION = "inflation"
    GDP = "gdp"
    EMPLOYMENT = "employment"
    TRADE = "trade"
    FISCAL = "fiscal"
    MONETARY = "monetary"
    EXCHANGE_RATES = "exchange_rates"
    COMMODITIES = "commodities"
    CONSUMER = "consumer"
    INDUSTRIAL = "industrial"
    SENTIMENT = "sentiment"


class MacroIndicator(Base):
    """Macroeconomic indicator."""

    __tablename__ = "macro_indicators"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Identification
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    category: Mapped[MacroCategory] = mapped_column(
        SQLEnum(MacroCategory), nullable=False, index=True
    )
    frequency: Mapped[MacroFrequency] = mapped_column(
        SQLEnum(MacroFrequency), default=MacroFrequency.MONTHLY
    )
    unit: Mapped[str] = mapped_column(String(50), nullable=False)  # %, bps, index, INR, USD, etc.

    # Geographic
    country: Mapped[str] = mapped_column(String(50), default="IN", index=True)
    region: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Value
    value: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    previous_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    consensus: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)

    # Change
    change: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    change_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)

    # Period
    period_start: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    period_end: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    # Source
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    source_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Timestamps
    created_at: Mapped[created_at]

    # Indexes
    __table_args__ = (
        Index("ix_macro_code_period", "code", "period_end"),
        Index("ix_macro_category_country", "category", "country"),
        Index("ix_macro_period", "period_start", "period_end"),
    )

    def __repr__(self) -> str:
        return f"<MacroIndicator(code={self.code}, value={self.value}, period={self.period_end})>"