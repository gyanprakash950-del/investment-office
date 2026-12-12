"""Audit Pydantic schemas."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, ConfigDict
from app.models.audit import AuditEventType, AuditSeverity


class AuditLogResponse(BaseModel):
    """Schema for audit log response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: str
    event_type: AuditEventType
    severity: AuditSeverity
    category: str
    actor_type: str
    actor_id: str | None
    actor_name: str | None
    subject_type: str | None
    subject_id: str | None
    message: str
    details: dict[str, Any]
    before_state: dict[str, Any] | None
    after_state: dict[str, Any] | None
    correlation_id: str | None
    causation_id: str | None
    session_id: str | None
    is_regulatory: bool
    regulatory_ref: str | None
    requires_retention: bool
    retention_until: datetime | None
    ip_address: str | None
    user_agent: str | None
    timestamp: datetime
    received_at: datetime