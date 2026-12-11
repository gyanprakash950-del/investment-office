"""Audit log model for full audit trail."""

import enum
from datetime import datetime
from typing import Annotated, Optional

from sqlalchemy import DateTime, Enum as SQLEnum, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, created_at


class AuditAction(str, enum.Enum):
    """Audit action types."""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    EXECUTE = "execute"
    APPROVE = "approve"
    REJECT = "reject"
    ESCALATE = "escalate"
    OVERRIDE = "override"
    CONFIG_CHANGE = "config_change"


class AuditSeverity(str, enum.Enum):
    """Audit severity levels."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditLog(Base):
    """Audit log entry for compliance and debugging."""

    __tablename__ = "audit_logs"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Actor
    actor_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    actor_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # user, agent, system
    actor_role: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Action
    action: Mapped[AuditAction] = mapped_column(SQLEnum(AuditAction), nullable=False, index=True)
    severity: Mapped[AuditSeverity] = mapped_column(SQLEnum(AuditSeverity), default=AuditSeverity.INFO)

    # Target
    target_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    target_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Details
    description: Mapped[str] = mapped_column(Text, nullable=False)
    before_state: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    after_state: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    meta_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON

    # Context
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    session_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    request_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Result
    success: Mapped[bool] = mapped_column(default=True, index=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[created_at]

    # Indexes
    __table_args__ = (
        Index("ix_audit_actor_time", "actor_id", "created_at"),
        Index("ix_audit_target_time", "target_type", "target_id", "created_at"),
        Index("ix_audit_action_time", "action", "created_at"),
        Index("ix_audit_severity_time", "severity", "created_at"),
        Index("ix_audit_session", "session_id"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, actor={self.actor_id}, action={self.action.value}, target={self.target_type}:{self.target_id})>"