"""Strategy API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_strategy_service, get_pagination
from app.schemas.strategy import StrategyCreate, StrategyUpdate, StrategyResponse
from app.models.strategy import StrategyType, StrategyStatus

router = APIRouter(prefix="/strategies", tags=["strategies"])


# Strategy CRUD
@router.post("/", response_model=StrategyResponse, status_code=201)
async def create_strategy(
    data: StrategyCreate,
    creator_id: int = Query(...),
    strategy_service=Depends(get_strategy_service),
):
    """Create a new strategy."""
    try:
        strategy = await strategy_service.create_strategy(data, creator_id)
        return strategy
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[StrategyResponse])
async def list_strategies(
    strategy_type: StrategyType | None = Query(None),
    status: StrategyStatus | None = Query(None),
    creator_id: int | None = Query(None),
    owner_id: int | None = Query(None),
    portfolio_id: int | None = Query(None),
    is_active: bool | None = Query(None),
    pagination: dict = Depends(get_pagination),
    strategy_service=Depends(get_strategy_service),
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
async def get_strategy(
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
):
    """Get strategy by ID."""
    strategy = await strategy_service.get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.get("/code/{strategy_code}", response_model=StrategyResponse)
async def get_strategy_by_code(
    strategy_code: str,
    strategy_service=Depends(get_strategy_service),
):
    """Get strategy by strategy_id code."""
    strategy = await strategy_service.get_strategy_by_code(strategy_code)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.patch("/{strategy_id}", response_model=StrategyResponse)
async def update_strategy(
    strategy_id: int,
    data: StrategyUpdate,
    strategy_service=Depends(get_strategy_service),
):
    """Update strategy."""
    strategy = await strategy_service.update_strategy(strategy_id, data)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.delete("/{strategy_id}", status_code=204)
async def delete_strategy(
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
):
    """Delete strategy (only if not live)."""
    try:
        success = await strategy_service.delete_strategy(strategy_id)
        if not success:
            raise HTTPException(status_code=404, detail="Strategy not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Strategy Lifecycle
@router.post("/{strategy_id}/deploy")
async def deploy_strategy(
    strategy_id: int,
    allocated_capital: float = Query(..., gt=0),
    strategy_service=Depends(get_strategy_service),
):
    """Deploy strategy with allocated capital."""
    try:
        strategy = await strategy_service.deploy_strategy(strategy_id, allocated_capital)
        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")
        return {"status": "deployed", "strategy_id": strategy_id, "allocated_capital": allocated_capital}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{strategy_id}/pause")
async def pause_strategy(
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
):
    """Pause a live strategy."""
    try:
        strategy = await strategy_service.pause_strategy(strategy_id)
        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")
        return {"status": "paused", "strategy_id": strategy_id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{strategy_id}/stop")
async def stop_strategy(
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
):
    """Stop a strategy."""
    try:
        strategy = await strategy_service.stop_strategy(strategy_id)
        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")
        return {"status": "stopped", "strategy_id": strategy_id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Performance
@router.get("/{strategy_id}/summary")
async def get_strategy_summary(
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
):
    """Get strategy summary with key metrics."""
    summary = await strategy_service.get_strategy_summary(strategy_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return summary


@router.get("/{strategy_id}/risk-limits")
async def check_strategy_risk_limits(
    strategy_id: int,
    strategy_service=Depends(get_strategy_service),
):
    """Check strategy against risk limits."""
    return await strategy_service.check_risk_limits(strategy_id)


@router.post("/{strategy_id}/performance")
async def update_strategy_performance(
    strategy_id: int,
    pnl: float,
    trade_result: dict,
    strategy_service=Depends(get_strategy_service),
):
    """Update strategy performance after trade."""
    strategy = await strategy_service.update_performance(strategy_id, pnl, trade_result)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return {"status": "updated", "total_pnl": float(strategy.total_pnl)}