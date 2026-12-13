"""Portfolio API routes."""


from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies import (
    get_admin_user,
    get_current_active_user,
    get_pagination,
    get_portfolio_service,
)
from app.models.portfolio import PortfolioStatus
from app.schemas.portfolio import (
    PortfolioCreate,
    PortfolioDetailResponse,
    PortfolioResponse,
    PortfolioSummaryResponse,
    PortfolioUpdate,
    PositionCreate,
    PositionResponse,
    PositionUpdate,
)

router = APIRouter(prefix="/portfolios", tags=["portfolios"])

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


# Portfolio CRUD
@router.post("/", response_model=PortfolioResponse, status_code=201)
@limiter.limit("10/minute")
async def create_portfolio(
    request: Request,
    data: PortfolioCreate,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Create a new portfolio."""
    try:
        return await portfolio_service.create_portfolio(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=list[PortfolioResponse])
@limiter.limit("60/minute")
async def list_portfolios(
    request: Request,
    status: PortfolioStatus | None = Query(None),
    pagination: dict = Depends(get_pagination),
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """List portfolios with filters."""
    return await portfolio_service.list_portfolios(
        skip=pagination["skip"],
        limit=pagination["limit"],
        status=status,
    )


@router.get("/{portfolio_id}", response_model=PortfolioDetailResponse)
@limiter.limit("60/minute")
async def get_portfolio(
    request: Request,
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Get portfolio by ID with positions."""
    portfolio = await portfolio_service.get_portfolio(portfolio_id)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return portfolio


@router.get("/{portfolio_id}/summary", response_model=PortfolioSummaryResponse)
@limiter.limit("60/minute")
async def get_portfolio_summary(
    request: Request,
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Get portfolio summary with key metrics."""
    summary = await portfolio_service.get_portfolio_summary(portfolio_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return summary


@router.patch("/{portfolio_id}", response_model=PortfolioResponse)
@limiter.limit("20/minute")
async def update_portfolio(
    request: Request,
    portfolio_id: int,
    data: PortfolioUpdate,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Update portfolio."""
    portfolio = await portfolio_service.update_portfolio(portfolio_id, data)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return portfolio


@router.delete("/{portfolio_id}", status_code=204)
@limiter.limit("5/minute")
async def delete_portfolio(
    request: Request,
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_admin_user),
):
    """Delete portfolio (admin only)."""
    success = await portfolio_service.delete_portfolio(portfolio_id)
    if not success:
        raise HTTPException(status_code=404, detail="Portfolio not found")


# Portfolio Operations
@router.post("/{portfolio_id}/recalculate")
@limiter.limit("10/minute")
async def recalculate_portfolio(
    request: Request,
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Recalculate portfolio metrics from positions and market data."""
    portfolio = await portfolio_service.recalculate_portfolio(portfolio_id)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return {"status": "recalculated", "portfolio_id": portfolio_id}


@router.get("/{portfolio_id}/risk-limits")
@limiter.limit("30/minute")
async def check_risk_limits(
    request: Request,
    portfolio_id: int,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Check portfolio against risk limits."""
    return await portfolio_service.check_risk_limits(portfolio_id)


@router.post("/{portfolio_id}/var")
@limiter.limit("10/minute")
async def calculate_var(
    request: Request,
    portfolio_id: int,
    confidence_level: float = 0.95,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Calculate Value at Risk for portfolio."""
    portfolio = await portfolio_service.get_portfolio(portfolio_id)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    var = await portfolio_service.calculate_var(portfolio_id, confidence_level)
    return {"portfolio_id": portfolio_id, "var": float(var), "confidence_level": confidence_level}


# Position Management
@router.post("/{portfolio_id}/positions", response_model=PositionResponse, status_code=201)
@limiter.limit("20/minute")
async def add_position(
    request: Request,
    portfolio_id: int,
    data: PositionCreate,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Add a position to portfolio."""
    try:
        return await portfolio_service.add_position(portfolio_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{portfolio_id}/positions", response_model=list[PositionResponse])
@limiter.limit("60/minute")
async def get_positions(
    request: Request,
    portfolio_id: int,
    is_open: bool | None = Query(None),
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Get all positions for a portfolio."""
    return await portfolio_service.get_positions(portfolio_id, is_open)


@router.get("/{portfolio_id}/positions/{position_id}", response_model=PositionResponse)
@limiter.limit("60/minute")
async def get_position(
    request: Request,
    portfolio_id: int,
    position_id: int,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Get specific position."""
    position = await portfolio_service.get_position(position_id)
    if not position or position.portfolio_id != portfolio_id:
        raise HTTPException(status_code=404, detail="Position not found")
    return position


@router.patch("/{portfolio_id}/positions/{position_id}", response_model=PositionResponse)
@limiter.limit("20/minute")
async def update_position(
    request: Request,
    portfolio_id: int,
    position_id: int,
    data: PositionUpdate,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Update position."""
    position = await portfolio_service.update_position(position_id, data)
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    return position


@router.delete("/{portfolio_id}/positions/{position_id}", status_code=204)
@limiter.limit("10/minute")
async def close_position(
    request: Request,
    portfolio_id: int,
    position_id: int,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
):
    """Close a position."""
    success = await portfolio_service.close_position(position_id)
    if not success:
        raise HTTPException(status_code=404, detail="Position not found")
    return {"status": "closed"}


# Real-time valuation
@router.get("/{portfolio_id}/positions/{position_id}/value")
@limiter.limit("60/minute")
async def get_position_value(
    request: Request,
    portfolio_id: int,
    position_id: int,
    portfolio_service=Depends(get_portfolio_service),
    current_user=Depends(get_current_active_user),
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
