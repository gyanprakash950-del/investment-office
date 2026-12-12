"""Trading API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_trading_service, get_pagination
from app.schemas.trading import (
    OrderCreate, OrderUpdate, OrderResponse,
    TradeResponse,
    OrderAlgorithmCreate, OrderAlgorithmResponse,
    ExecutionResult,
)
from app.models.trading import OrderStatus, OrderSide, OrderType

router = APIRouter(prefix="/trading", tags=["trading"])


# Order Management
@router.post("/orders", response_model=OrderResponse, status_code=201)
async def create_order(
    data: OrderCreate,
    trading_service=Depends(get_trading_service),
):
    """Create a new order."""
    try:
        order = await trading_service.create_order(data)
        return order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/orders", response_model=List[OrderResponse])
async def list_orders(
    status: OrderStatus | None = Query(None),
    side: OrderSide | None = Query(None),
    symbol: str | None = Query(None),
    strategy_id: int | None = Query(None),
    portfolio_id: int | None = Query(None),
    agent_id: int | None = Query(None),
    pagination: dict = Depends(get_pagination),
    trading_service=Depends(get_trading_service),
):
    """List orders with filters."""
    orders = await trading_service.list_orders(
        skip=pagination["skip"],
        limit=pagination["limit"],
        status=status,
        side=side,
        symbol=symbol,
        strategy_id=strategy_id,
        portfolio_id=portfolio_id,
        agent_id=agent_id,
    )
    return orders


@router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    trading_service=Depends(get_trading_service),
):
    """Get order by ID."""
    order = await trading_service.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.patch("/orders/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: int,
    data: OrderUpdate,
    trading_service=Depends(get_trading_service),
):
    """Update order."""
    order = await trading_service.update_order(order_id, data)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/orders/{order_id}/cancel")
async def cancel_order(
    order_id: int,
    trading_service=Depends(get_trading_service),
):
    """Cancel an order."""
    success = await trading_service.cancel_order(order_id)
    if not success:
        raise HTTPException(status_code=404, detail="Order not found or cannot be cancelled")
    return {"status": "cancelled", "order_id": order_id}


@router.post("/orders/{order_id}/execute")
async def execute_order(
    order_id: int,
    current_price: float,
    trading_service=Depends(get_trading_service),
):
    """Execute an order against current market price."""
    try:
        execution = await trading_service.execute_order(order_id, current_price)
        return execution
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Trade History
@router.get("/trades", response_model=List[TradeResponse])
async def list_trades(
    symbol: str | None = Query(None),
    order_id: int | None = Query(None),
    portfolio_id: int | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    pagination: dict = Depends(get_pagination),
    trading_service=Depends(get_trading_service),
):
    """List trades with filters."""
    trades = await trading_service.list_trades(
        skip=pagination["skip"],
        limit=pagination["limit"],
        symbol=symbol,
        order_id=order_id,
        portfolio_id=portfolio_id,
    )
    return trades


@router.get("/trades/{trade_id}", response_model=TradeResponse)
async def get_trade(
    trade_id: int,
    trading_service=Depends(get_trading_service),
):
    """Get trade by ID."""
    trade = await trading_service.get_trade(trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade


# Algorithmic Execution
@router.post("/algorithms", response_model=OrderAlgorithmResponse, status_code=201)
async def create_algorithm(
    data: OrderAlgorithmCreate,
    trading_service=Depends(get_trading_service),
):
    """Create a new execution algorithm."""
    try:
        algorithm = await trading_service.create_algorithm(data)
        return algorithm
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/algorithms", response_model=List[OrderAlgorithmResponse])
async def list_algorithms(
    is_active: bool | None = Query(None),
    pagination: dict = Depends(get_pagination),
    trading_service=Depends(get_trading_service),
):
    """List execution algorithms."""
    return await trading_service.list_algorithms(
        skip=pagination["skip"],
        limit=pagination["limit"],
        is_active=is_active,
    )


@router.get("/algorithms/{algorithm_id}", response_model=OrderAlgorithmResponse)
async def get_algorithm(
    algorithm_id: int,
    trading_service=Depends(get_trading_service),
):
    """Get algorithm by ID."""
    algorithm = await trading_service.get_algorithm(algorithm_id)
    if not algorithm:
        raise HTTPException(status_code=404, detail="Algorithm not found")
    return algorithm


@router.post("/execute/algorithm")
async def execute_with_algorithm(
    data: ExecutionResult,
    trading_service=Depends(get_trading_service),
):
    """Execute order using specified algorithm."""
    try:
        result = await trading_service.execute_with_algorithm(
            data.order_id,
            data.algorithm_name,
            data.market_data,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Cost Estimation
@router.post("/estimate-cost")
async def estimate_cost(
    symbol: str,
    quantity: float,
    price: float,
    side: OrderSide,
    order_type: OrderType = OrderType.MARKET,
    trading_service=Depends(get_trading_service),
):
    """Estimate trading costs for an order."""
    cost = await trading_service.estimate_cost(symbol, quantity, price, side, order_type)
    return cost


# Order Slicing Preview
@router.post("/preview-slices")
async def preview_slices(
    symbol: str,
    total_quantity: float,
    algorithm: str,
    duration_minutes: int = 60,
    trading_service=Depends(get_trading_service),
):
    """Preview order slicing for algorithm."""
    slices = await trading_service.preview_slices(
        symbol, total_quantity, algorithm, duration_minutes
    )
    return {"slices": slices, "total_quantity": total_quantity, "algorithm": algorithm}


# Execution Analytics
@router.get("/analytics/execution-quality")
async def get_execution_quality(
    symbol: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    trading_service=Depends(get_trading_service),
):
    """Get execution quality analytics."""
    return await trading_service.get_execution_quality(symbol, start_date, end_date)


@router.get("/analytics/slippage")
async def get_slippage_analysis(
    symbol: str | None = Query(None),
    algorithm: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    trading_service=Depends(get_trading_service),
):
    """Get slippage analysis."""
    return await trading_service.get_slippage_analysis(symbol, algorithm, start_date, end_date)