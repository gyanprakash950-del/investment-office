"""Audit API routes."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies import (
    get_admin_user,
    get_audit_service,
    get_pagination,
)
from app.models.audit import AuditEventType, AuditSeverity
from app.schemas.audit import AuditLogResponse

router = APIRouter(prefix="/audit", tags=["audit"])

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


@router.get("/logs", response_model=list[AuditLogResponse])
@limiter.limit("30/minute")
async def list_audit_logs(
    request: Request,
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
    current_user=Depends(get_admin_user),
):
    """Query audit logs with filters (admin only)."""
    return await audit_service.get_audit_logs(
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


@router.get("/logs/{correlation_id}/trail", response_model=list[AuditLogResponse])
@limiter.limit("30/minute")
async def get_audit_trail(
    request: Request,
    correlation_id: str,
    audit_service=Depends(get_audit_service),
    current_user=Depends(get_admin_user),
):
    """Get complete audit trail for a correlation ID (admin only)."""
    return await audit_service.get_audit_trail(correlation_id)


@router.get("/logs/regulatory", response_model=list[AuditLogResponse])
@limiter.limit("30/minute")
async def get_regulatory_logs(
    request: Request,
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    pagination: dict = Depends(get_pagination),
    audit_service=Depends(get_audit_service),
    current_user=Depends(get_admin_user),
):
    """Get regulatory audit logs (admin only)."""
    return await audit_service.get_audit_logs(
        skip=pagination["skip"],
        limit=pagination["limit"],
        is_regulatory=True,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/stats")
@limiter.limit("30/minute")
async def get_audit_stats(
    request: Request,
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    audit_service=Depends(get_audit_service),
    current_user=Depends(get_admin_user),
):
    """Get audit log statistics (admin only)."""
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
@limiter.limit("30/minute")
async def get_compliance_violations(
    request: Request,
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    audit_service=Depends(get_audit_service),
    current_user=Depends(get_admin_user),
):
    """Get compliance violations (admin only)."""
    return await audit_service.get_audit_logs(
        category="compliance",
        severity=AuditSeverity.WARNING,
        start_date=start_date,
        end_date=end_date,
        limit=100,
    )
