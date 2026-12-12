"""Portfolio API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_portfolio_service, get_pagination
from app.schemas.portfolio import (
    PortfolioCreate, PortfolioUpdate, PortfolioResponse,
    PortfolioSummaryResponse, PortfolioDetailResponse,
    PositionCreate, PositionUpdate, PositionResponse,
)

router = APIRouter(prefix="/portfolios", tags=["portfolios"])


# Portfolio CRUD
@router.post("/", response_model=PortfolioResponse, status_code=201)
async def create_portfolio(
    data: PortfolioCreate,
    portfolio_service=Depends(get_portfolio_service),
):
    """Create a new portfolio."""
    try:
        portfolio = await portfolio_service.create_portfolio(data)
        return portfolio
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[PortfolioResponse])
async def list_portfolios(
    is_active: bool | None = Query(None),
    pagination: dict = Depends(get_pagination),
    portfolio_service=Depends(get_portfolio_service),
):
    """List portfolios with filters."""
    portfolios = await portfolio_service.list_portfolios(
        skip=pagination["skip"],
        limit=pagination["limit"],
        is_active=is_active,
    )
    return portfolios


@router.get("/{portfolio_id}", response_model=PortfolioDetailResponse)
async def get_portfolio(
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
):
    """Get portfolio by ID with positions."""
    portfolio = await portfolio_service.get_portfolio(portfolio_id)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return portfolio


@router.get("/{portfolio_id}/summary", response_model=PortfolioSummaryResponse)
async def get_portfolio_summary(
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
):
    """Get portfolio summary with key metrics."""
    summary = await portfolio_service.get_portfolio_summary(portfolio_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return summary


@router.patch("/{portfolio_id}", response_model=PortfolioResponse)
async def update_portfolio(
    portfolio_id: int,
    data: PortfolioUpdate,
    portfolio_service=Depends(get_portfolio_service),
):
    """Update portfolio."""
    portfolio = await portfolio_service.update_portfolio(portfolio_id, data)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return portfolio


@router.delete("/{portfolio_id}", status_code=204)
async def delete_portfolio(
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
):
    """Delete portfolio."""
    success = await portfolio_service.delete_portfolio(portfolio_id)
    if not success:
        raise HTTPException(status_code=404, detail="Portfolio not found")


# Portfolio Operations
@router.post("/{portfolio_id}/recalculate")
async def recalculate_portfolio(
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
):
    """Recalculate portfolio metrics from positions and market data."""
    portfolio = await portfolio_service.recalculate_portfolio(portfolio_id)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return {"status": "recalculated", "portfolio_id": portfolio_id}


@router.get("/{portfolio_id}/risk-limits")
async def check_risk_limits(
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
):
    """Check portfolio against risk limits."""
    return await portfolio_service.check_risk_limits(portfolio_id)


@router.post("/{portfolio_id}/var")
async def calculate_var(
    portfolio_id: int,
    confidence_level: float = 0.95,
    portfolio_service=Depends(get_portfolio_service),
):
    """Calculate Value at Risk for portfolio."""
    portfolio = await portfolio_service.get_portfolio(portfolio_id)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    var = await portfolio_service.calculate_var(portfolio_id, confidence_level)
    return {"portfolio_id": portfolio_id, "var": float(var), "confidence_level": confidence_level}


# Position Management
@router.post("/{portfolio_id}/positions", response_model=PositionResponse, status_code=201)
async def add_position(
    portfolio_id: int,
    data: PositionCreate,
    portfolio_service=Depends(get_portfolio_service),
):
    """Add a position to portfolio."""
    try:
        position = await portfolio_service.add_position(portfolio_id, data)
        return position
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{portfolio_id}/positions", response_model=List[PositionResponse])
async def get_positions(
    portfolio_id: int,
    is_open: bool | None = Query(None),
    portfolio_service=Depends(get_portfolio_service),
):
    """Get all positions for a portfolio."""
    return await portfolio_service.get_positions(portfolio_id, is_open)


@router.get("/{portfolio_id}/positions/{position_id}", response_model=PositionResponse)
async def get_position(
    portfolio_id: int,
    position_id: int,
    portfolio_service=Depends(get_portfolio_service),
):
    """Get specific position."""
    position = await portfolio_service.get_position(position_id)
    if not position or position.portfolio_id != portfolio_id:
        raise HTTPException(status_code=404, detail="Position not found")
    return position


@router.patch("/{portfolio_id}/positions/{position_id}", response_model=PositionResponse)
async def update_position(
    portfolio_id: int,
    position_id: int,
    data: PositionUpdate,
    portfolio_service=Depends(get_portfolio_service),
):
    """Update position."""
    position = await portfolio_service.update_position(position_id, data)
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    return position


@router.delete("/{portfolio_id}/positions/{position_id}", status_code=204)
async def close_position(
    portfolio_id: int,
    position_id: int,
    portfolio_service=Depends(get_portfolio_service),
):
    """Close a position."""
    success = await portfolio_service.close_position(position_id)
    if not success:
        raise HTTPException(status_code=404, detail="Position not found")
    return {"status": "closed"}


# Real-time valuation
@router.get("/{portfolio_id}/positions/{position_id}/value")
async def get_position_value(
    portfolio_id: int,
    position_id: int,
    portfolio_service=Depends(get_portfolio_service),
):
    """Get real-time position value."""
    position = await portfolio_service.get_position(position_id)
    if not position or position.portfolio_id != portfolio_id:
        raise HTTPException(status_code=404, detail="Position not found")

    current_price = await portfolio_service._get_current_price(position.symbol)
    return {
        "position_id": position_id,
        "symbol": position.symbol,
        "quantity": float(position.quantity),
        "current_price": float(current_price),
        "market_value": float(position.quantity * current_price),
        "unrealized_pnl": float((current_price - position.avg_entry_price) * position.quantity),
    }