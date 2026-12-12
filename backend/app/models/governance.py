"""Governance models for voting, deliberation, and performance reviews."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import (
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Enum,
    Index,
    Text,
    JSON,
    Numeric,
    CheckConstraint,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.market import Signal
    from app.models.portfolio import Portfolio
    from app.models.trading import Order


class VoteType(str, enum.Enum):
    """Vote type."""

    FOR = "for"
    AGAINST = "against"
    ABSTAIN = "abstain"


class VoteStatus(str, enum.Enum):
    """Vote status."""

    PENDING = "pending"
    CAST = "cast"
    WITHDRAWN = "withdrawn"


class DeliberationType(str, enum.Enum):
    """Deliberation type."""

    PROPOSAL = "proposal"
    DISCUSSION = "discussion"
    DECISION = "decision"
    ESCALATION = "escalation"


class DeliberationStatus(str, enum.Enum):
    """Deliberation status."""

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    CONCLUDED = "concluded"
    ARCHIVED = "archived"


class PerformanceReviewType(str, enum.Enum):
    """Performance review type."""

    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUAL = "annual"
    SPECIAL = "special"


class Vote(Base):
    """Vote model for agent voting on signals/proposals."""

    __tablename__ = "votes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vote_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Voter
    agent_id: Mapped[int] = mapped_column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)

    # Subject
    signal_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("signals.id", ondelete="CASCADE"), nullable=True, index=True)
    deliberation_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("deliberations.id", ondelete="CASCADE"), nullable=True, index=True)

    # Vote Details
    vote_type: Mapped[VoteType] = mapped_column(Enum(VoteType), nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    is_veto: Mapped[bool] = mapped_column(Boolean, default=False)
    veto_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Reasoning
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)

    # Status
    status: Mapped[VoteStatus] = mapped_column(Enum(VoteStatus), default=VoteStatus.PENDING)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    cast_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    agent: Mapped["Agent"] = relationship("Agent", back_populates="votes")
    signal: Mapped["Signal | None"] = relationship("Signal", back_populates="votes")
    deliberation: Mapped["Deliberation | None"] = relationship("Deliberation", back_populates="votes")

    # Indexes
    __table_args__ = (
        Index("ix_votes_agent_signal", "agent_id", "signal_id"),
        Index("ix_votes_deliberation", "deliberation_id"),
        Index("ix_votes_type_status", "vote_type", "status"),
        UniqueConstraint("agent_id", "signal_id", name="uq_vote_agent_signal"),
        UniqueConstraint("agent_id", "deliberation_id", name="uq_vote_agent_deliberation"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_vote_confidence_range"),
    )


class Deliberation(Base):
    """Deliberation model for agent discussions and decision making."""

    __tablename__ = "deliberations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    deliberation_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Initiator
    agent_id: Mapped[int] = mapped_column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)

    # Subject (optional - can be general discussion)
    signal_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("signals.id", ondelete="SET NULL"), nullable=True, index=True)
    order_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)
    portfolio_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("portfolios.id", ondelete="SET NULL"), nullable=True)

    # Deliberation Details
    deliberation_type: Mapped[DeliberationType] = mapped_column(Enum(DeliberationType), default=DeliberationType.DISCUSSION)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    context: Mapped[dict] = mapped_column(JSON, default=dict)

    # Status
    status: Mapped[DeliberationStatus] = mapped_column(Enum(DeliberationStatus), default=DeliberationStatus.OPEN, index=True)
    priority: Mapped[int] = mapped_column(Integer, default=1)  # 1=low, 2=medium, 3=high, 4=critical

    # Voting
    requires_vote: Mapped[bool] = mapped_column(Boolean, default=False)
    voting_threshold: Mapped[float] = mapped_column(Float, default=0.5)  # Weighted majority needed
    voting_deadline: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    votes_for_weight: Mapped[float] = mapped_column(Float, default=0.0)
    votes_against_weight: Mapped[float] = mapped_column(Float, default=0.0)
    total_voting_weight: Mapped[float] = mapped_column(Float, default=0.0)
    veto_cast: Mapped[bool] = mapped_column(Boolean, default=False)
    veto_cast_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)

    # Outcome
    outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision: Mapped[str | None] = mapped_column(Text, nullable=True)
    action_items: Mapped[list[dict]] = mapped_column(JSON, default=list)

    # Participants
    participants: Mapped[list[int]] = mapped_column(JSON, default=list)  # agent_ids

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    concluded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    agent: Mapped["Agent"] = relationship("Agent", foreign_keys=[agent_id], back_populates="deliberations")
    veto_agent: Mapped["Agent | None"] = relationship("Agent", foreign_keys=[veto_cast_by])
    votes: Mapped[list["Vote"]] = relationship("Vote", back_populates="deliberation", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("ix_deliberations_agent_status", "agent_id", "status"),
        Index("ix_deliberations_signal", "signal_id"),
        Index("ix_deliberations_deadline", "voting_deadline"),
        Index("ix_deliberations_priority_status", "priority", "status"),
        CheckConstraint("priority >= 1 AND priority <= 4", name="ck_deliberation_priority_range"),
    )


class PerformanceReview(Base):
    """Performance review model for agent evaluation."""

    __tablename__ = "performance_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Subject
    agent_id: Mapped[int] = mapped_column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)

    # Reviewer (can be system or another agent)
    reviewer_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)

    # Period
    review_type: Mapped[PerformanceReviewType] = mapped_column(Enum(PerformanceReviewType), default=PerformanceReviewType.MONTHLY)
    period_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # Metrics
    total_decisions: Mapped[int] = mapped_column(Integer, default=0)
    correct_decisions: Mapped[int] = mapped_column(Integer, default=0)
    accuracy_pct: Mapped[float] = mapped_column(Float, default=0.0)
    total_pnl_contribution: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    signals_generated: Mapped[int] = mapped_column(Integer, default=0)
    signals_executed: Mapped[int] = mapped_column(Integer, default=0)
    signals_successful: Mapped[int] = mapped_column(Integer, default=0)
    votes_cast: Mapped[int] = mapped_column(Integer, default=0)
    vetoes_used: Mapped[int] = mapped_column(Integer, default=0)
    vetoes_justified: Mapped[int] = mapped_column(Integer, default=0)
    deliberations_initiated: Mapped[int] = mapped_column(Integer, default=0)
    deliberations_participated: Mapped[int] = mapped_column(Integer, default=0)

    # Risk Metrics
    max_drawdown_period: Mapped[float] = mapped_column(Float, default=0.0)
    var_breaches: Mapped[int] = mapped_column(Integer, default=0)
    risk_limit_breaches: Mapped[int] = mapped_column(Integer, default=0)

    # Behavioral
    collaboration_score: Mapped[float] = mapped_column(Float, default=50.0)
    initiative_score: Mapped[float] = mapped_column(Float, default=50.0)
    compliance_score: Mapped[float] = mapped_column(Float, default=100.0)
    learning_score: Mapped[float] = mapped_column(Float, default=50.0)

    # Overall Score
    overall_score: Mapped[float] = mapped_column(Float, default=50.0)
    performance_grade: Mapped[str] = mapped_column(String(2), default="C")  # A+, A, B+, B, C+, C, D, F

    # Consequences
    warning_issued: Mapped[bool] = mapped_column(Boolean, default=False)
    probation: Mapped[bool] = mapped_column(Boolean, default=False)
    demotion_risk: Mapped[bool] = mapped_column(Boolean, default=False)
    termination_risk: Mapped[bool] = mapped_column(Boolean, default=False)
    bonus_eligible: Mapped[bool] = mapped_column(Boolean, default=False)

    # Feedback
    strengths: Mapped[list[str]] = mapped_column(JSON, default=list)
    weaknesses: Mapped[list[str]] = mapped_column(JSON, default=list)
    improvement_areas: Mapped[list[str]] = mapped_column(JSON, default=list)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    agent_response: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    agent: Mapped["Agent"] = relationship("Agent", foreign_keys=[agent_id], back_populates="performance_reviews")
    reviewer: Mapped["Agent | None"] = relationship("Agent", foreign_keys=[reviewer_id])

    # Indexes
    __table_args__ = (
        Index("ix_performance_reviews_agent_period", "agent_id", "period_start", "period_end"),
        Index("ix_performance_reviews_type_period", "review_type", "period_end"),
        Index("ix_performance_reviews_score", "overall_score"),
        Index("ix_performance_reviews_risk", "probation", "demotion_risk", "termination_risk"),
        UniqueConstraint("agent_id", "period_start", "period_end", name="uq_performance_review_agent_period"),
        CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="ck_performance_score_range"),
    )