"""Audit API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_audit_service, get_pagination
from app.schemas.audit import AuditLogResponse
from app.models.audit import AuditEventType, AuditSeverity

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/logs", response_model=List[AuditLogResponse])
async def list_audit_logs(
    event_type: AuditEventType | None = Query(None),
    category: str | None = Query(None),
    actor_type: str | None = Query(None),
    actor_id: str | None = Query(None),
    subject_type: str | None = Query(None),
    subject_id: str | None = Query(None),
    correlation_id: str | None = Query(None),
    severity: AuditSeverity | None = Query(None),
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    is_regulatory: bool | None = Query(None),
    pagination: dict = Depends(get_pagination),
    audit_service=Depends(get_audit_service),
):
    """Query audit logs with filters."""
    logs = await audit_service.get_audit_logs(
        skip=pagination["skip"],
        limit=pagination["limit"],
        event_type=event_type,
        category=category,
        actor_type=actor_type,
        actor_id=actor_id,
        subject_type=subject_type,
        subject_id=subject_id,
        correlation_id=correlation_id,
        severity=severity,
        start_date=start_date,
        end_date=end_date,
        is_regulatory=is_regulatory,
    )
    return logs


@router.get("/logs/{correlation_id}/trail", response_model=List[AuditLogResponse])
async def get_audit_trail(
    correlation_id: str,
    audit_service=Depends(get_audit_service),
):
    """Get complete audit trail for a correlation ID."""
    return await audit_service.get_audit_trail(correlation_id)


@router.get("/logs/regulatory", response_model=List[AuditLogResponse])
async def get_regulatory_logs(
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    pagination: dict = Depends(get_pagination),
    audit_service=Depends(get_audit_service),
):
    """Get regulatory audit logs."""
    return await audit_service.get_audit_logs(
        skip=pagination["skip"],
        limit=pagination["limit"],
        is_regulatory=True,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/stats")
async def get_audit_stats(
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    audit_service=Depends(get_audit_service),
):
    """Get audit log statistics."""
    # This would aggregate counts by category, severity, etc.
    return {
        "total_events": 0,
        "by_category": {},
        "by_severity": {},
        "by_actor_type": {},
        "regulatory_events": 0,
        "period": {"start": start_date, "end": end_date},
    }


@router.get("/compliance/violations")
async def get_compliance_violations(
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    audit_service=Depends(get_audit_service),
):
    """Get compliance violations."""
    return await audit_service.get_audit_logs(
        category="compliance",
        severity=AuditSeverity.WARNING,
        start_date=start_date,
        end_date=end_date,
        limit=100,
    )