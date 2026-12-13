"""Trading API routes."""


from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies import (
    get_admin_user,
    get_current_active_user,
    get_pagination,
    get_trading_service,
)
from app.models.trading import OrderSide, OrderStatus, OrderType
from app.schemas.trading import (
    ExecutionResult,
    OrderAlgorithmCreate,
    OrderAlgorithmResponse,
    OrderCreate,
    OrderResponse,
    OrderUpdate,
    TradeResponse,
)

router = APIRouter(prefix="/trading", tags=["trading"])

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


# Order Management
@router.post("/orders", response_model=OrderResponse, status_code=201)
@limiter.limit("20/minute")
async def create_order(
    request: Request,
    data: OrderCreate,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Create a new order."""
    try:
        return await trading_service.create_order(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/orders", response_model=list[OrderResponse])
@limiter.limit("60/minute")
async def list_orders(
    request: Request,
    status: OrderStatus | None = Query(None),
    side: OrderSide | None = Query(None),
    symbol: str | None = Query(None),
    strategy_id: int | None = Query(None),
    portfolio_id: int | None = Query(None),
    agent_id: int | None = Query(None),
    pagination: dict = Depends(get_pagination),
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """List orders with filters."""
    return await trading_service.list_orders(
        skip=pagination["skip"],
        limit=pagination["limit"],
        status=status,
        side=side,
        symbol=symbol,
        strategy_id=strategy_id,
        portfolio_id=portfolio_id,
        agent_id=agent_id,
    )


@router.get("/orders/{order_id}", response_model=OrderResponse)
@limiter.limit("60/minute")
async def get_order(
    request: Request,
    order_id: int,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Get order by ID."""
    order = await trading_service.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.patch("/orders/{order_id}", response_model=OrderResponse)
@limiter.limit("20/minute")
async def update_order(
    request: Request,
    order_id: int,
    data: OrderUpdate,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Update order."""
    order = await trading_service.update_order(order_id, data)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/orders/{order_id}/cancel")
@limiter.limit("10/minute")
async def cancel_order(
    request: Request,
    order_id: int,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Cancel an order."""
    success = await trading_service.cancel_order(order_id)
    if not success:
        raise HTTPException(status_code=404, detail="Order not found or cannot be cancelled")
    return {"status": "cancelled", "order_id": order_id}


@router.post("/orders/{order_id}/execute")
@limiter.limit("20/minute")
async def execute_order(
    request: Request,
    order_id: int,
    current_price: float,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Execute an order against current market price."""
    try:
        return await trading_service.execute_order(order_id, current_price)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Trade History
@router.get("/trades", response_model=list[TradeResponse])
@limiter.limit("60/minute")
async def list_trades(
    request: Request,
    symbol: str | None = Query(None),
    order_id: int | None = Query(None),
    portfolio_id: int | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    pagination: dict = Depends(get_pagination),
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """List trades with filters."""
    return await trading_service.list_trades(
        skip=pagination["skip"],
        limit=pagination["limit"],
        symbol=symbol,
        order_id=order_id,
        portfolio_id=portfolio_id,
    )


@router.get("/trades/{trade_id}", response_model=TradeResponse)
@limiter.limit("60/minute")
async def get_trade(
    request: Request,
    trade_id: int,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Get trade by ID."""
    trade = await trading_service.get_trade(trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade


# Algorithmic Execution
@router.post("/algorithms", response_model=OrderAlgorithmResponse, status_code=201)
@limiter.limit("10/minute")
async def create_algorithm(
    request: Request,
    data: OrderAlgorithmCreate,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_admin_user),
):
    """Create a new execution algorithm (admin only)."""
    try:
        return await trading_service.create_algorithm(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/algorithms", response_model=list[OrderAlgorithmResponse])
@limiter.limit("30/minute")
async def list_algorithms(
    request: Request,
    is_active: bool | None = Query(None),
    pagination: dict = Depends(get_pagination),
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """List execution algorithms."""
    return await trading_service.list_algorithms(
        skip=pagination["skip"],
        limit=pagination["limit"],
        is_active=is_active,
    )


@router.get("/algorithms/{algorithm_id}", response_model=OrderAlgorithmResponse)
@limiter.limit("30/minute")
async def get_algorithm(
    request: Request,
    algorithm_id: int,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Get algorithm by ID."""
    algorithm = await trading_service.get_algorithm(algorithm_id)
    if not algorithm:
        raise HTTPException(status_code=404, detail="Algorithm not found")
    return algorithm


@router.post("/execute/algorithm")
@limiter.limit("20/minute")
async def execute_with_algorithm(
    request: Request,
    data: ExecutionResult,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Execute order using specified algorithm."""
    try:
        return await trading_service.execute_with_algorithm(
            data.order_id,
            data.algorithm_name,
            data.market_data,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Cost Estimation
@router.post("/estimate-cost")
@limiter.limit("30/minute")
async def estimate_cost(
    request: Request,
    symbol: str,
    quantity: float,
    price: float,
    side: OrderSide,
    order_type: OrderType = OrderType.MARKET,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Estimate trading costs for an order."""
    return await trading_service.estimate_cost(symbol, quantity, price, side, order_type)


# Order Slicing Preview
@router.post("/preview-slices")
@limiter.limit("30/minute")
async def preview_slices(
    request: Request,
    symbol: str,
    total_quantity: float,
    algorithm: str,
    duration_minutes: int = 60,
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Preview order slicing for algorithm."""
    slices = await trading_service.preview_slices(
        symbol, total_quantity, algorithm, duration_minutes
    )
    return {"slices": slices, "total_quantity": total_quantity, "algorithm": algorithm}


# Execution Analytics
@router.get("/analytics/execution-quality")
@limiter.limit("30/minute")
async def get_execution_quality(
    request: Request,
    symbol: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Get execution quality analytics."""
    return await trading_service.get_execution_quality(symbol, start_date, end_date)


@router.get("/analytics/slippage")
@limiter.limit("30/minute")
async def get_slippage_analysis(
    request: Request,
    symbol: str | None = Query(None),
    algorithm: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    trading_service=Depends(get_trading_service),
    current_user=Depends(get_current_active_user),
):
    """Get slippage analysis."""
    return await trading_service.get_slippage_analysis(symbol, algorithm, start_date, end_date)
