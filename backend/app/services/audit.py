"""Audit service for immutable event logging."""

import logging
import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog, AuditEventType, AuditSeverity
from app.models.agent import Agent

logger = logging.getLogger(__name__)


class AuditService:
    """Service for audit logging."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def log_event(
        self,
        event_type: AuditEventType,
        category: str,
        message: str,
        actor_type: str = "system",
        actor_id: str | None = None,
        actor_name: str | None = None,
        subject_type: str | None = None,
        subject_id: str | None = None,
        details: dict[str, Any] | None = None,
        before_state: dict[str, Any] | None = None,
        after_state: dict[str, Any] | None = None,
        correlation_id: str | None = None,
        causation_id: str | None = None,
        session_id: str | None = None,
        severity: AuditSeverity = AuditSeverity.INFO,
        is_regulatory: bool = False,
        regulatory_ref: str | None = None,
        requires_retention: bool = True,
        retention_days: int = 2555,  # 7 years default
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuditLog:
        """Log an audit event."""
        event = AuditLog(
            event_id=f"AUDIT-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}",
            event_type=event_type,
            severity=severity,
            category=category,
            actor_type=actor_type,
            actor_id=actor_id,
            actor_name=actor_name,
            subject_type=subject_type,
            subject_id=subject_id,
            message=message,
            details=details or {},
            before_state=before_state,
            after_state=after_state,
            correlation_id=correlation_id,
            causation_id=causation_id,
            session_id=session_id,
            is_regulatory=is_regulatory,
            regulatory_ref=regulatory_ref,
            requires_retention=requires_retention,
            retention_until=datetime.utcnow() + timedelta(days=retention_days) if requires_retention else None,
            ip_address=ip_address,
            user_agent=user_agent,
            timestamp=datetime.utcnow(),
        )
        self.session.add(event)
        await self.session.commit()
        return event

    async def log_agent_event(
        self,
        agent: Agent,
        event_type: AuditEventType,
        message: str,
        details: dict[str, Any] | None = None,
        before_state: dict[str, Any] | None = None,
        after_state: dict[str, Any] | None = None,
        severity: AuditSeverity = AuditSeverity.INFO,
    ) -> AuditLog:
        """Log an agent-related event."""
        return await self.log_event(
            event_type=event_type,
            category="agent",
            message=message,
            actor_type="agent",
            actor_id=agent.agent_id,
            actor_name=agent.name,
            details=details,
            before_state=before_state,
            after_state=after_state,
            severity=severity,
        )

    async def log_trading_event(
        self,
        event_type: AuditEventType,
        message: str,
        order_id: str | None = None,
        trade_id: str | None = None,
        portfolio_id: str | None = None,
        symbol: str | None = None,
        actor_type: str = "agent",
        actor_id: str | None = None,
        actor_name: str | None = None,
        details: dict[str, Any] | None = None,
        before_state: dict[str, Any] | None = None,
        after_state: dict[str, Any] | None = None,
        severity: AuditSeverity = AuditSeverity.INFO,
    ) -> AuditLog:
        """Log a trading-related event."""
        subject_type = "order" if order_id else "trade" if trade_id else "portfolio"
        subject_id = order_id or trade_id or portfolio_id
        return await self.log_event(
            event_type=event_type,
            category="trading",
            message=message,
            actor_type=actor_type,
            actor_id=actor_id,
            actor_name=actor_name,
            subject_type=subject_type,
            subject_id=subject_id,
            details=details or {"symbol": symbol} if symbol else details,
            before_state=before_state,
            after_state=after_state,
            severity=severity,
            is_regulatory=event_type in [
                AuditEventType.ORDER_SUBMITTED,
                AuditEventType.ORDER_FILLED,
                AuditEventType.TRADE_EXECUTED,
                AuditEventType.TRADE_SETTLED,
            ],
        )

    async def log_signal_event(
        self,
        event_type: AuditEventType,
        message: str,
        signal_id: str,
        agent: Agent,
        details: dict[str, Any] | None = None,
        severity: AuditSeverity = AuditSeverity.INFO,
    ) -> AuditLog:
        """Log a signal-related event."""
        return await self.log_event(
            event_type=event_type,
            category="signal",
            message=message,
            actor_type="agent",
            actor_id=agent.agent_id,
            actor_name=agent.name,
            subject_type="signal",
            subject_id=signal_id,
            details=details,
            severity=severity,
        )

    async def log_governance_event(
        self,
        event_type: AuditEventType,
        message: str,
        vote_id: str | None = None,
        deliberation_id: str | None = None,
        agent: Agent | None = None,
        details: dict[str, Any] | None = None,
        severity: AuditSeverity = AuditSeverity.INFO,
    ) -> AuditLog:
        """Log a governance-related event."""
        subject_type = "vote" if vote_id else "deliberation"
        subject_id = vote_id or deliberation_id
        return await self.log_event(
            event_type=event_type,
            category="governance",
            message=message,
            actor_type="agent" if agent else "system",
            actor_id=agent.agent_id if agent else None,
            actor_name=agent.name if agent else None,
            subject_type=subject_type,
            subject_id=subject_id,
            details=details,
            severity=severity,
        )

    async def log_compliance_event(
        self,
        event_type: AuditEventType,
        message: str,
        portfolio_id: str | None = None,
        order_id: str | None = None,
        details: dict[str, Any] | None = None,
        severity: AuditSeverity = AuditSeverity.WARNING,
    ) -> AuditLog:
        """Log a compliance-related event."""
        subject_type = "portfolio" if portfolio_id else "order"
        subject_id = portfolio_id or order_id
        return await self.log_event(
            event_type=event_type,
            category="compliance",
            message=message,
            actor_type="system",
            subject_type=subject_type,
            subject_id=subject_id,
            details=details,
            severity=severity,
            is_regulatory=True,
        )

    async def get_audit_logs(
        self,
        skip: int = 0,
        limit: int = 100,
        event_type: AuditEventType | None = None,
        category: str | None = None,
        actor_type: str | None = None,
        actor_id: str | None = None,
        subject_type: str | None = None,
        subject_id: str | None = None,
        correlation_id: str | None = None,
        severity: AuditSeverity | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        is_regulatory: bool | None = None,
    ) -> list[AuditLog]:
        """Query audit logs with filters."""
        stmt = select(AuditLog)
        if event_type:
            stmt = stmt.where(AuditLog.event_type == event_type)
        if category:
            stmt = stmt.where(AuditLog.category == category)
        if actor_type:
            stmt = stmt.where(AuditLog.actor_type == actor_type)
        if actor_id:
            stmt = stmt.where(AuditLog.actor_id == actor_id)
        if subject_type:
            stmt = stmt.where(AuditLog.subject_type == subject_type)
        if subject_id:
            stmt = stmt.where(AuditLog.subject_id == subject_id)
        if correlation_id:
            stmt = stmt.where(AuditLog.correlation_id == correlation_id)
        if severity:
            stmt = stmt.where(AuditLog.severity == severity)
        if start_date:
            stmt = stmt.where(AuditLog.timestamp >= start_date)
        if end_date:
            stmt = stmt.where(AuditLog.timestamp <= end_date)
        if is_regulatory is not None:
            stmt = stmt.where(AuditLog.is_regulatory == is_regulatory)

        stmt = stmt.offset(skip).limit(limit).order_by(AuditLog.timestamp.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_audit_trail(self, correlation_id: str) -> list[AuditLog]:
        """Get complete audit trail for a correlation ID."""
        return await self.get_audit_logs(correlation_id=correlation_id, limit=1000)

    from datetime import timedelta