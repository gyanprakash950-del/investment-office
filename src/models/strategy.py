"""Strategy model for trading strategies."""

import enum
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Optional

from sqlalchemy import DateTime, Enum as SQLEnum, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, created_at, updated_at


class StrategyType(str, enum.Enum):
    """Strategy types."""
    CORE_FUNDAMENTAL = "core_fundamental"
    TACTICAL_MOMENTUM = "tactical_momentum"
    EVENT_DRIVEN = "event_driven"
    MACRO_THEMATIC = "macro_thematic"
    ARBITRAGE = "arbitrage"
    HEDGING = "hedging"
    CUSTOM = "custom"


class StrategyStatus(str, enum.Enum):
    """Strategy status."""
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    ARCHIVED = "archived"


class Strategy(Base):
    """Trading strategy configuration."""

    __tablename__ = "strategies"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Identity
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    strategy_type: Mapped[StrategyType] = mapped_column(SQLEnum(StrategyType), nullable=False, index=True)
    status: Mapped[StrategyStatus] = mapped_column(SQLEnum(StrategyStatus), default=StrategyStatus.ACTIVE, index=True)

    # Allocation
    allocation_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    max_positions: Mapped[int] = mapped_column(default=10)
    min_holding_days: Mapped[int] = mapped_column(default=30)

    # Risk parameters
    max_position_size: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0.10)
    max_sector_exposure: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0.30)
    stop_loss_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0.08)
    take_profit_tiers: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON

    # Entry/Exit rules
    entry_rules: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    exit_rules: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    filters: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON

    # Universe
    universe: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON (indices, sectors, custom)
    benchmark: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Performance tracking
    total_return: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    annualized_return: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    sharpe_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    max_drawdown: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    win_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    profit_factor: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)

    # Metadata
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parameters: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    tags: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array

    # Ownership
    owner_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Timestamps
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    stopped_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Indexes
    __table_args__ = (
        Index("ix_strategy_type_status", "strategy_type", "status"),
        Index("ix_strategy_owner", "owner_id"),
    )

    def __repr__(self) -> str:
        return f"<Strategy(id={self.id}, name={self.name}, type={self.strategy_type.value}, status={self.status.value})>"