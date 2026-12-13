"""Strategy API routes."""


from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies import (
    get_admin_user,
    get_current_active_user,
    get_pagination,
    get_strategy_service,
)
from app.models.strategy import StrategyStatus, StrategyType
from app.schemas.strategy import StrategyCreate, StrategyResponse, StrategyUpdate

router = APIRouter(prefix="/strategies", tags=["strategies"])

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


# Strategy CRUD
@router.post("/", response_model=StrategyResponse, status_code=201)
@limiter.limit("10/minute")
async def create_strategy(
    request: Request,
    data: StrategyCreate,
    creator_id: int = Query(...),
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_current_active_user),
):
    """Create a new strategy."""
    try:
        return await strategy_service.create_strategy(data, creator_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=list[StrategyResponse])
@limiter.limit("60/minute")
async def list_strategies(
    request: Request,
    strategy_type: StrategyType | None = Query(None),
    status: StrategyStatus | None = Query(None),
    creator_id: int | None = Query(None),
    owner_id: int | None = Query(None),
    portfolio_id: int | None = Query(None),
    is_active: bool | None = Query(None),
    pagination: dict = Depends(get_pagination),
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_current_active_user),
):
    """List strategies with filters."""
    return await strategy_service.list_strategies(
        skip=pagination["skip"],
        limit=pagination["limit"],
        strategy_type=strategy_type,
        status=status,
        creator_id=creator_id,
        owner_id=owner_id,
        portfolio_id=portfolio_id,
        is_active=is_active,
    )


@router.get("/{strategy_id}", response_model=StrategyResponse)
@limiter.limit("60/minute")
async def get_strategy(
    request: Request,
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_current_active_user),
):
    """Get strategy by ID."""
    strategy = await strategy_service.get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.get("/code/{strategy_code}", response_model=StrategyResponse)
@limiter.limit("60/minute")
async def get_strategy_by_code(
    request: Request,
    strategy_code: str,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_current_active_user),
):
    """Get strategy by strategy_id code."""
    strategy = await strategy_service.get_strategy_by_code(strategy_code)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.patch("/{strategy_id}", response_model=StrategyResponse)
@limiter.limit("20/minute")
async def update_strategy(
    request: Request,
    strategy_id: int,
    data: StrategyUpdate,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_current_active_user),
):
    """Update strategy."""
    strategy = await strategy_service.update_strategy(strategy_id, data)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.delete("/{strategy_id}", status_code=204)
@limiter.limit("5/minute")
async def delete_strategy(
    request: Request,
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_admin_user),
):
    """Delete strategy (only if not live) - admin only."""
    try:
        success = await strategy_service.delete_strategy(strategy_id)
        if not success:
            raise HTTPException(status_code=404, detail="Strategy not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Strategy Lifecycle
@router.post("/{strategy_id}/deploy")
@limiter.limit("10/minute")
async def deploy_strategy(
    request: Request,
    strategy_id: int,
    allocated_capital: float = Query(..., gt=0),
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_admin_user),
):
    """Deploy strategy with allocated capital (admin only)."""
    try:
        strategy = await strategy_service.deploy_strategy(strategy_id, allocated_capital)
        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")
        return {"status": "deployed", "strategy_id": strategy_id, "allocated_capital": allocated_capital}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{strategy_id}/pause")
@limiter.limit("10/minute")
async def pause_strategy(
    request: Request,
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_admin_user),
):
    """Pause a live strategy (admin only)."""
    try:
        strategy = await strategy_service.pause_strategy(strategy_id)
        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")
        return {"status": "paused", "strategy_id": strategy_id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{strategy_id}/stop")
@limiter.limit("10/minute")
async def stop_strategy(
    request: Request,
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_admin_user),
):
    """Stop a strategy (admin only)."""
    try:
        strategy = await strategy_service.stop_strategy(strategy_id)
        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")
        return {"status": "stopped", "strategy_id": strategy_id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Performance
@router.get("/{strategy_id}/summary")
@limiter.limit("60/minute")
async def get_strategy_summary(
    request: Request,
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_current_active_user),
):
    """Get strategy summary with key metrics."""
    summary = await strategy_service.get_strategy_summary(strategy_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return summary


@router.get("/{strategy_id}/risk-limits")
@limiter.limit("30/minute")
async def check_strategy_risk_limits(
    request: Request,
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_current_active_user),
):
    """Check strategy against risk limits."""
    return await strategy_service.check_risk_limits(strategy_id)


@router.post("/{strategy_id}/performance")
@limiter.limit("20/minute")
async def update_strategy_performance(
    request: Request,
    strategy_id: int,
    pnl: float,
    trade_result: dict,
    strategy_service=Depends(get_strategy_service),
    current_user=Depends(get_admin_user),
):
    """Update strategy performance after trade (admin only)."""
    strategy = await strategy_service.update_performance(strategy_id, pnl, trade_result)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return {"status": "updated", "total_pnl": float(strategy.total_pnl)}
