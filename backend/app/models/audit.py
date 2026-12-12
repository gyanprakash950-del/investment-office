"""Audit log model for immutable event trail."""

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
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.portfolio import Portfolio


class AuditEventType(str, enum.Enum):
    """Audit event type categories."""

    # Agent Events
    AGENT_CREATED = "agent_created"
    AGENT_UPDATED = "agent_updated"
    AGENT_DEACTIVATED = "agent_deactivated"
    AGENT_PERFORMANCE_REVIEW = "agent_performance_review"
    AGENT_WARNING = "agent_warning"
    AGENT_PROBATION = "agent_probation"
    AGENT_DEMOTION = "agent_demotion"
    AGENT_TERMINATION = "agent_termination"

    # Trading Events
    ORDER_CREATED = "order_created"
    ORDER_SUBMITTED = "order_submitted"
    ORDER_FILLED = "order_filled"
    ORDER_PARTIAL_FILL = "order_partial_fill"
    ORDER_CANCELLED = "order_cancelled"
    ORDER_REJECTED = "order_rejected"
    ORDER_EXPIRED = "order_expired"
    TRADE_EXECUTED = "trade_executed"
    TRADE_SETTLED = "trade_settled"

    # Signal Events
    SIGNAL_GENERATED = "signal_generated"
    SIGNAL_APPROVED = "signal_approved"
    SIGNAL_REJECTED = "signal_rejected"
    SIGNAL_VETOED = "signal_vetoed"
    SIGNAL_EXECUTED = "signal_executed"
    SIGNAL_EXPIRED = "signal_expired"

    # Governance Events
    VOTE_CAST = "vote_cast"
    VOTE_WITHDRAWN = "vote_withdrawn"
    DELIBERATION_STARTED = "deliberation_started"
    DELIBERATION_CONCLUDED = "deliberation_concluded"
    DELIBERATION_VOTE_INITIATED = "deliberation_vote_initiated"

    # Portfolio Events
    PORTFOLIO_CREATED = "portfolio_created"
    PORTFOLIO_REBALANCED = "portfolio_rebalanced"
    PORTFOLIO_RISK_BREACH = "portfolio_risk_breach"
    POSITION_OPENED = "position_opened"
    POSITION_CLOSED = "position_closed"
    POSITION_ADJUSTED = "position_adjusted"

    # Compliance Events
    COMPLIANCE_CHECK_PASSED = "compliance_check_passed"
    COMPLIANCE_CHECK_FAILED = "compliance_check_failed"
    COMPLIANCE_VIOLATION = "compliance_violation"
    REGULATORY_REPORT_FILED = "regulatory_report_filed"

    # System Events
    SYSTEM_STARTUP = "system_startup"
    SYSTEM_SHUTDOWN = "system_shutdown"
    SYSTEM_ERROR = "system_error"
    CONFIG_CHANGED = "config_changed"
    DATA_PROVIDER_ERROR = "data_provider_error"
    MARKET_HOURS_CHANGE = "market_hours_change"


class AuditSeverity(str, enum.Enum):
    """Audit event severity."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditLog(Base):
    """Immutable audit log for all system events."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    # Event Classification
    event_type: Mapped[AuditEventType] = mapped_column(Enum(AuditEventType), nullable=False, index=True)
    severity: Mapped[AuditSeverity] = mapped_column(Enum(AuditSeverity), default=AuditSeverity.INFO, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # agent, trading, signal, governance, portfolio, compliance, system

    # Actor
    actor_type: Mapped[str] = mapped_column(String(20), nullable=False)  # agent, system, user, external
    actor_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)  # agent_id, user_id, system
    actor_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Subject (what was affected)
    subject_type: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)  # order, signal, portfolio, agent, etc.
    subject_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)

    # Event Details
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict)  # Structured event data
    before_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # State before change
    after_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # State after change

    # Context
    correlation_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)  # For linking related events
    causation_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)  # What caused this event
    session_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)

    # Compliance & Regulatory
    is_regulatory: Mapped[bool] = mapped_column(Boolean, default=False)
    regulatory_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    requires_retention: Mapped[bool] = mapped_column(Boolean, default=True)
    retention_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # IP/Network (for external actors)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Timestamps
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index("ix_audit_logs_timestamp", "timestamp"),
        Index("ix_audit_logs_actor", "actor_type", "actor_id"),
        Index("ix_audit_logs_subject", "subject_type", "subject_id"),
        Index("ix_audit_logs_category_severity", "category", "severity"),
        Index("ix_audit_logs_correlation", "correlation_id"),
        Index("ix_audit_logs_regulatory", "is_regulatory", "timestamp"),
    )