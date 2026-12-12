"""Configuration API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_config_service, get_pagination
from app.schemas.config import (
    SystemConfigCreate, SystemConfigUpdate, SystemConfigResponse,
)
from app.models.config import ConfigScope

router = APIRouter(prefix="/config", tags=["config"])


@router.post("/", response_model=SystemConfigResponse, status_code=201)
async def create_config(
    data: SystemConfigCreate,
    changed_by: str = Query("api"),
    config_service=Depends(get_config_service),
):
    """Create a new configuration."""
    try:
        config = await config_service.create_config(data, changed_by)
        return config
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[SystemConfigResponse])
async def list_configs(
    scope: ConfigScope | None = Query(None),
    scope_id: str | None = Query(None),
    pagination: dict = Depends(get_pagination),
    config_service=Depends(get_config_service),
):
    """List configurations."""
    return await config_service.list_configs(
        scope=scope,
        scope_id=scope_id,
        skip=pagination["skip"],
        limit=pagination["limit"],
    )


@router.get("/initialize")
async def initialize_defaults(
    config_service=Depends(get_config_service),
):
    """Initialize default system configurations."""
    return await config_service.initialize_defaults()


@router.get("/{key}", response_model=SystemConfigResponse)
async def get_config(
    key: str,
    scope: ConfigScope = Query(ConfigScope.GLOBAL),
    scope_id: str | None = Query(None),
    config_service=Depends(get_config_service),
):
    """Get configuration value."""
    config = await config_service.get_config(key, scope, scope_id)
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    return config


@router.get("/{key}/value")
async def get_config_value(
    key: str,
    default: str | None = Query(None),
    scope: ConfigScope = Query(ConfigScope.GLOBAL),
    scope_id: str | None = Query(None),
    config_service=Depends(get_config_service),
):
    """Get configuration value with type conversion."""
    value = await config_service.get_config_value(key, default, scope, scope_id)
    return {"key": key, "value": value, "scope": scope.value, "scope_id": scope_id}


@router.patch("/{key}", response_model=SystemConfigResponse)
async def update_config(
    key: str,
    data: SystemConfigUpdate,
    scope: ConfigScope = Query(ConfigScope.GLOBAL),
    scope_id: str | None = Query(None),
    changed_by: str = Query("api"),
    change_reason: str | None = Query(None),
    config_service=Depends(get_config_service),
):
    """Update configuration value."""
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
async def delete_config(
    key: str,
    scope: ConfigScope = Query(ConfigScope.GLOBAL),
    scope_id: str | None = Query(None),
    config_service=Depends(get_config_service),
):
    """Delete configuration."""
    try:
        success = await config_service.delete_config(key, scope, scope_id)
        if not success:
            raise HTTPException(status_code=404, detail="Config not found")
        return {"status": "deleted", "key": key}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Convenience endpoints for common config groups
@router.get("/trading-costs")
async def get_trading_costs(
    config_service=Depends(get_config_service),
):
    """Get all trading cost parameters."""
    return await config_service.get_trading_costs()


@router.get("/risk-limits")
async def get_risk_limits(
    config_service=Depends(get_config_service),
):
    """Get all risk limit parameters."""
    return await config_service.get_risk_limits()


@router.get("/agent-performance")
async def get_agent_performance_config(
    config_service=Depends(get_config_service),
):
    """Get agent performance configuration."""
    return await config_service.get_agent_performance_config()


@router.get("/voting")
async def get_voting_config(
    config_service=Depends(get_config_service),
):
    """Get voting configuration."""
    return await config_service.get_voting_config()


@router.get("/market-hours")
async def get_market_hours(
    config_service=Depends(get_config_service),
):
    """Get market hours configuration."""
    return await config_service.get_market_hours()


@router.get("/data-providers")
async def get_data_provider_config(
    config_service=Depends(get_config_service),
):
    """Get data provider configuration."""
    return await config_service.get_data_provider_config()