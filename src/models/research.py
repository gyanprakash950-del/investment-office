"""Research report model for analyst reports."""

import enum
from datetime import datetime
from typing import Annotated, Optional

from sqlalchemy import DateTime, Enum as SQLEnum, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, created_at, updated_at


class ReportType(str, enum.Enum):
    """Type of research report."""
    INITIATION = "initiation"
    UPDATE = "update"
    EARNINGS = "earnings"
    SECTOR = "sector"
    MACRO = "macro"
    TECHNICAL = "technical"
    IDEA = "idea"
    RISK = "risk"


class Rating(str, enum.Enum):
    """Investment rating."""
    STRONG_BUY = "strong_buy"
    BUY = "buy"
    HOLD = "hold"
    SELL = "sell"
    STRONG_SELL = "strong_sell"
    NOT_RATED = "not_rated"


class ResearchReport(Base):
    """Research report from analysts."""

    __tablename__ = "research_reports"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Author
    author_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    author_role: Mapped[str] = mapped_column(String(50), nullable=False)

    # Subject
    symbol_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)
    sector: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Report details
    report_type: Mapped[ReportType] = mapped_column(SQLEnum(ReportType), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Recommendation
    rating: Mapped[Rating] = mapped_column(SQLEnum(Rating), default=Rating.NOT_RATED, index=True)
    target_price: Mapped[Optional[float]] = mapped_column(nullable=True)
    current_price: Mapped[Optional[float]] = mapped_column(nullable=True)
    upside_pct: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Key metrics
    key_metrics: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    risks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    catalysts: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON

    # Status
    is_published: Mapped[bool] = mapped_column(default=False, index=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Metadata
    source: Mapped[str] = mapped_column(String(50), default="internal")
    tags: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array

    # Timestamps
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]

    # Indexes
    __table_args__ = (
        Index("ix_research_symbol_type", "symbol_id", "report_type"),
        Index("ix_research_author_published", "author_id", "is_published"),
        Index("ix_research_rating", "rating"),
    )

    def __repr__(self) -> str:
        return f"<ResearchReport(id={self.id}, title={self.title[:50]}, rating={self.rating.value})>"