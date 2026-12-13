"""Trading Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.trading import (
    AlgorithmType,
    OrderSide,
    OrderStatus,
    OrderTimeInForce,
    OrderType,
    TradeStatus,
)


class OrderAlgorithmBase(BaseModel):
    """Base order algorithm schema."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., min_length=1, max_length=50)
    algorithm_type: AlgorithmType
    parameters: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class OrderAlgorithmCreate(OrderAlgorithmBase):
    """Schema for creating an order algorithm."""
    pass


class OrderAlgorithmResponse(OrderAlgorithmBase):
    """Schema for order algorithm response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class CostBreakdown(BaseModel):
    """Cost breakdown for a trade."""

    model_config = ConfigDict(from_attributes=True)

    commission: float = 0.0
    stt: float = 0.0
    exchange_charges: float = 0.0
    sebi_fees: float = 0.0
    stamp_duty: float = 0.0
    gst: float = 0.0
    dp_charges: float = 0.0
    total_cost: float = 0.0


class CostBreakdownResponse(CostBreakdown):
    """Cost breakdown response with gross/net values."""

    model_config = ConfigDict(from_attributes=True)

    gross_value: float = 0.0
    net_value: float = 0.0
    side: OrderSide
    quantity: int
    price: float


class OrderBase(BaseModel):
    """Base order schema."""

    model_config = ConfigDict(from_attributes=True)

    portfolio_id: int
    agent_id: int
    algorithm_id: int | None = None
    symbol: str = Field(..., min_length=1, max_length=50)
    exchange: str = Field(default="NSE", max_length=20)
    isin: str | None = Field(None, max_length=20)
    side: OrderSide
    order_type: OrderType = OrderType.MARKET
    time_in_force: OrderTimeInForce = OrderTimeInForce.DAY
    quantity: int = Field(..., gt=0)
    limit_price: float | None = Field(None, ge=0.0)
    stop_price: float | None = Field(None, ge=0.0)
    strategy_name: str | None = Field(None, max_length=100)
    signal_id: int | None = None
    reasoning: str | None = None
    tags: list[str] = Field(default_factory=list)


class OrderCreate(OrderBase):
    """Schema for creating an order."""
    pass


class OrderUpdate(BaseModel):
    """Schema for updating an order."""

    model_config = ConfigDict(from_attributes=True)

    limit_price: float | None = Field(None, ge=0.0)
    stop_price: float | None = Field(None, ge=0.0)
    status: OrderStatus | None = None
    filled_quantity: int | None = Field(None, ge=0)
    avg_fill_price: float | None = Field(None, ge=0.0)
    exchange_order_id: str | None = Field(None, max_length=50)
    broker_order_id: str | None = Field(None, max_length=50)
    tags: list[str] | None = None


class OrderResponse(OrderBase):
    """Schema for order response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: str
    filled_quantity: int
    remaining_quantity: int
    avg_fill_price: float | None
    status: OrderStatus
    estimated_commission: float
    estimated_stt: float
    estimated_exchange_charges: float
    estimated_sebi_fees: float
    estimated_stamp_duty: float
    estimated_gst: float
    estimated_dp_charges: float
    estimated_total_cost: float
    actual_commission: float
    actual_stt: float
    actual_exchange_charges: float
    actual_sebi_fees: float
    actual_stamp_duty: float
    actual_gst: float
    actual_dp_charges: float
    actual_total_cost: float
    exchange_order_id: str | None
    broker_order_id: str | None
    parent_order_id: int | None
    slice_number: int
    total_slices: int
    created_at: datetime
    updated_at: datetime
    submitted_at: datetime | None
    filled_at: datetime | None
    cancelled_at: datetime | None
    expires_at: datetime | None
    portfolio_name: str | None = None
    agent_name: str | None = None
    algorithm_name: str | None = None


class TradeResponse(BaseModel):
    """Schema for trade response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    trade_id: str
    order_id: int
    portfolio_id: int
    symbol: str
    exchange: str
    isin: str | None
    side: OrderSide
    quantity: int
    price: float
    gross_value: float
    commission: float
    stt: float
    exchange_charges: float
    sebi_fees: float
    stamp_duty: float
    gst: float
    dp_charges: float
    total_costs: float
    net_value: float
    strategy_name: str | None
    exchange_trade_id: str | None
    broker_trade_id: str | None
    trade_timestamp: datetime
    settlement_date: datetime | None
    status: TradeStatus
    is_intraday: bool
    tags: list[str]
    notes: str | None
    created_at: datetime
    updated_at: datetime
    portfolio_name: str | None = None


class ExecutionResult(BaseModel):
    """Order execution result."""

    model_config = ConfigDict(from_attributes=True)

    success: bool
    order_id: int | None = None
    order_ids: list[int] = []
    message: str | None = None
    trades: list[TradeResponse] = []
    total_filled: int = 0
    avg_price: float | None = None
    total_costs: float = 0.0
