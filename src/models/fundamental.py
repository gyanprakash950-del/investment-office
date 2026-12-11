"""Fundamental model for financial statements and ratios."""

import enum
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Optional

from sqlalchemy import Date, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, created_at


class PeriodType(str, enum.Enum):
    """Financial period type."""
    ANNUAL = "annual"
    QUARTERLY = "quarterly"
    TTM = "ttm"


class StatementType(str, enum.Enum):
    """Financial statement type."""
    INCOME = "income"
    BALANCE_SHEET = "balance_sheet"
    CASH_FLOW = "cash_flow"


class Fundamental(Base):
    """Fundamental data for a symbol."""

    __tablename__ = "fundamentals"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Foreign key
    symbol_id: Mapped[int] = mapped_column(ForeignKey("symbols.id"), index=True, nullable=False)

    # Period info
    period_type: Mapped[PeriodType] = mapped_column(index=True, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    fiscal_year: Mapped[int] = mapped_column(nullable=False)
    fiscal_quarter: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Income Statement
    revenue: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    gross_profit: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    operating_income: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    net_income: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    eps_basic: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    eps_diluted: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    ebitda: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)

    # Balance Sheet
    total_assets: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    total_liabilities: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    total_equity: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    current_assets: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    current_liabilities: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    cash: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    debt: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    shares_outstanding: Mapped[Optional[int]] = mapped_column(nullable=True)

    # Cash Flow
    operating_cash_flow: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    investing_cash_flow: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    financing_cash_flow: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    free_cash_flow: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)
    capex: Mapped[Optional[Decimal]] = mapped_column(Numeric(20, 2), nullable=True)

    # Ratios
    pe_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    pb_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    ps_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    ev_ebitda: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    roe: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    roa: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    roic: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    debt_to_equity: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    current_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    quick_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    gross_margin: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    operating_margin: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    net_margin: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    dividend_yield: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    payout_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)

    # Source
    source: Mapped[str] = mapped_column(String(50), nullable=False)

    # Timestamps
    created_at: Mapped[created_at]

    # Relationships
    symbol: Mapped["Symbol"] = relationship("Symbol", back_populates="fundamentals", lazy="joined")

    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint("symbol_id", "period_type", "period_end", "source", name="uq_fundamental_unique"),
        Index("ix_fundamental_symbol_period", "symbol_id", "period_type", "period_end"),
        Index("ix_fundamental_fiscal", "fiscal_year", "fiscal_quarter"),
    )

    def __repr__(self) -> str:
        return f"<Fundamental(symbol_id={self.symbol_id}, period={self.period_type.value}, end={self.period_end})>"