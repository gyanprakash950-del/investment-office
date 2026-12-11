"""News item model for financial news."""

import enum
from datetime import datetime
from typing import Annotated, Optional

from sqlalchemy import DateTime, Enum as SQLEnum, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, created_at


class NewsCategory(str, enum.Enum):
    """News categories."""
    MARKET = "market"
    EARNINGS = "earnings"
    ECONOMY = "economy"
    POLICY = "policy"
    CORPORATE = "corporate"
    SECTOR = "sector"
    IPO = "ipo"
    MA = "mergers_acquisitions"
    DIVIDEND = "dividend"
    ANALYST = "analyst_rating"
    GENERAL = "general"


class NewsSentiment(str, enum.Enum):
    """News sentiment."""
    VERY_POSITIVE = "very_positive"
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    VERY_NEGATIVE = "very_negative"


class NewsItem(Base):
    """Financial news item."""

    __tablename__ = "news_items"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Source
    source: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, index=True)
    url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Content
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Classification
    category: Mapped[NewsCategory] = mapped_column(
        SQLEnum(NewsCategory), default=NewsCategory.GENERAL, index=True
    )
    sentiment: Mapped[NewsSentiment] = mapped_column(
        SQLEnum(NewsSentiment), default=NewsSentiment.NEUTRAL, index=True
    )
    sentiment_score: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Entities
    symbols: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array of symbol_ids
    sectors: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array

    # Timing
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    # Timestamps
    created_at: Mapped[created_at]

    # Indexes
    __table_args__ = (
        Index("ix_news_published_category", "published_at", "category"),
        Index("ix_news_sentiment", "sentiment", "published_at"),
        Index("ix_news_source_published", "source", "published_at"),
    )

    def __repr__(self) -> str:
        return f"<NewsItem(id={self.id}, title={self.title[:50]}, source={self.source}, sentiment={self.sentiment.value})>"