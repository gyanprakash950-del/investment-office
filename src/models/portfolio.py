"""Portfolio snapshot model for daily portfolio tracking."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Optional

from sqlalchemy import Date, DateTime, Index, Numeric, desc
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, created_at


class PortfolioSnapshot(Base):
    """Daily portfolio snapshot for performance tracking."""

    __tablename__ = "portfolio_snapshots"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Portfolio identification
    portfolio_id: Mapped[int] = mapped_column(index=True, nullable=False)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    # Capital
    initial_capital: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    invested_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    total_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)

    # P&L
    daily_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    daily_pnl_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0)
    unrealized_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    realized_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    total_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    total_pnl_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0)

    # Returns
    daily_return: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True)
    mtd_return: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True)
    ytd_return: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True)
    since_inception_return: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True)

    # Risk metrics
    var_95: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2), nullable=True)
    var_99: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2), nullable=True)
    max_drawdown: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    current_drawdown: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    sharpe_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    sortino_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    beta: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    volatility: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)

    # Exposure
    gross_exposure: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    net_exposure: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    long_exposure: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    short_exposure: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    cash_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=100)
    max_position_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    max_sector_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)

    # Position counts
    total_positions: Mapped[int] = mapped_column(default=0)
    long_positions: Mapped[int] = mapped_column(default=0)
    short_positions: Mapped[int] = mapped_column(default=0)

    # Timestamps
    created_at: Mapped[created_at]

    # Constraints and indexes
    __table_args__ = (
        Index("ix_portfolio_snapshot_date", "portfolio_id", "snapshot_date"),
        Index("ix_portfolio_snapshot_latest", "portfolio_id", desc("snapshot_date")),
    )

    def __repr__(self) -> str:
        return f"<PortfolioSnapshot(portfolio_id={self.portfolio_id}, date={self.snapshot_date}, value={self.total_value})>"