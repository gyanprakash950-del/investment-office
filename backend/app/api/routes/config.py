"""Configuration API routes."""


from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies import (
    get_admin_user,
    get_config_service,
    get_current_active_user,
    get_pagination,
)
from app.models.config import ConfigScope
from app.schemas.config import (
    SystemConfigCreate,
    SystemConfigResponse,
    SystemConfigUpdate,
)

router = APIRouter(prefix="/config", tags=["config"])

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


@router.post("/", response_model=SystemConfigResponse, status_code=201)
@limiter.limit("10/minute")
async def create_config(
    request: Request,
    data: SystemConfigCreate,
    changed_by: str = Query("api"),
    config_service=Depends(get_config_service),
    current_user=Depends(get_admin_user),
):
    """Create a new configuration (admin only)."""
    try:
        return await config_service.create_config(data, changed_by)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=list[SystemConfigResponse])
@limiter.limit("60/minute")
async def list_configs(
    request: Request,
    scope: ConfigScope | None = Query(None),
    scope_id: str | None = Query(None),
    pagination: dict = Depends(get_pagination),
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """List configurations."""
    return await config_service.list_configs(
        scope=scope,
        scope_id=scope_id,
        skip=pagination["skip"],
        limit=pagination["limit"],
    )


@router.get("/initialize")
@limiter.limit("5/minute")
async def initialize_defaults(
    request: Request,
    config_service=Depends(get_config_service),
    current_user=Depends(get_admin_user),
):
    """Initialize default system configurations (admin only)."""
    return await config_service.initialize_defaults()


@router.get("/{key}", response_model=SystemConfigResponse)
@limiter.limit("60/minute")
async def get_config(
    request: Request,
    key: str,
    scope: ConfigScope = Query(ConfigScope.GLOBAL),
    scope_id: str | None = Query(None),
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """Get configuration value."""
    config = await config_service.get_config(key, scope, scope_id)
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    return config


@router.get("/{key}/value")
@limiter.limit("60/minute")
async def get_config_value(
    request: Request,
    key: str,
    default: str | None = Query(None),
    scope: ConfigScope = Query(ConfigScope.GLOBAL),
    scope_id: str | None = Query(None),
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """Get configuration value with type conversion."""
    value = await config_service.get_config_value(key, default, scope, scope_id)
    return {"key": key, "value": value, "scope": scope.value, "scope_id": scope_id}


@router.patch("/{key}", response_model=SystemConfigResponse)
@limiter.limit("20/minute")
async def update_config(
    request: Request,
    key: str,
    data: SystemConfigUpdate,
    scope: ConfigScope = Query(ConfigScope.GLOBAL),
    scope_id: str | None = Query(None),
    changed_by: str = Query("api"),
    change_reason: str | None = Query(None),
    config_service=Depends(get_config_service),
    current_user=Depends(get_admin_user),
):
    """Update configuration value (admin only)."""
    try:
        config = await config_service.update_config(
            key, data, scope, scope_id, changed_by, change_reason
        )
        if not config:
            raise HTTPException(status_code=404, detail="Config not found")
        return config
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{key}")
@limiter.limit("5/minute")
async def delete_config(
    request: Request,
    key: str,
    scope: ConfigScope = Query(ConfigScope.GLOBAL),
    scope_id: str | None = Query(None),
    config_service=Depends(get_config_service),
    current_user=Depends(get_admin_user),
):
    """Delete configuration (admin only)."""
    try:
        success = await config_service.delete_config(key, scope, scope_id)
        if not success:
            raise HTTPException(status_code=404, detail="Config not found")
        return {"status": "deleted", "key": key}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Convenience endpoints for common config groups
@router.get("/trading-costs")
@limiter.limit("60/minute")
async def get_trading_costs(
    request: Request,
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """Get all trading cost parameters."""
    return await config_service.get_trading_costs()


@router.get("/risk-limits")
@limiter.limit("60/minute")
async def get_risk_limits(
    request: Request,
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """Get all risk limit parameters."""
    return await config_service.get_risk_limits()


@router.get("/agent-performance")
@limiter.limit("60/minute")
async def get_agent_performance_config(
    request: Request,
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """Get agent performance configuration."""
    return await config_service.get_agent_performance_config()


@router.get("/voting")
@limiter.limit("60/minute")
async def get_voting_config(
    request: Request,
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """Get voting configuration."""
    return await config_service.get_voting_config()


@router.get("/market-hours")
@limiter.limit("60/minute")
async def get_market_hours(
    request: Request,
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """Get market hours configuration."""
    return await config_service.get_market_hours()


@router.get("/data-providers")
@limiter.limit("60/minute")
async def get_data_provider_config(
    request: Request,
    config_service=Depends(get_config_service),
    current_user=Depends(get_current_active_user),
):
    """Get data provider configuration."""
    return await config_service.get_data_provider_config()
