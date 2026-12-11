"""Order models and types for the trading engine."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, List


class OrderSide(str, Enum):
    """Order side."""
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    """Order type."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderStatus(str, Enum):
    """Order status."""
    PENDING = "pending"
    OPEN = "open"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class TimeInForce(str, Enum):
    """Time in force."""
    DAY = "day"
    GTC = "gtc"
    IOC = "ioc"
    FOK = "fok"


class SlicingMethod(str, Enum):
    """Order slicing method."""
    NONE = "none"
    TWAP = "twap"
    VWAP = "vwap"
    POV = "pov"  # Percentage of Volume


@dataclass
class SlicingConfig:
    """Configuration for order slicing."""
    method: SlicingMethod = SlicingMethod.NONE
    slices: int = 1
    duration_minutes: int = 60
    participation_rate: Decimal = Decimal("0.10")  # For POV
    min_slice_size: Decimal = Decimal("1")


@dataclass
class Order:
    """Order representation for the trading engine."""
    symbol_id: int
    side: OrderSide
    quantity: Decimal
    order_type: OrderType = OrderType.MARKET
    limit_price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    time_in_force: TimeInForce = TimeInForce.DAY
    slicing: SlicingConfig = None
    portfolio_id: int = 1
    strategy_name: Optional[str] = None
    signal_name: Optional[str] = None
    client_order_id: Optional[str] = None
    notes: Optional[str] = None

    # Runtime fields
    id: Optional[int] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: Decimal = Decimal("0")
    remaining_quantity: Decimal = Decimal("0")
    avg_fill_price: Optional[Decimal] = None
    commission: Decimal = Decimal("0")
    slippage: Optional[Decimal] = None
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None

    def __post_init__(self):
        if self.remaining_quantity == 0:
            self.remaining_quantity = self.quantity
        if self.slicing is None:
            self.slicing = SlicingConfig()

    @property
    def is_active(self) -> bool:
        """Check if order is still active."""
        return self.status in [
            OrderStatus.PENDING,
            OrderStatus.OPEN,
            OrderStatus.PARTIAL,
        ]

    @property
    def is_complete(self) -> bool:
        """Check if order is complete (filled, cancelled, rejected, expired)."""
        return self.status in [
            OrderStatus.FILLED,
            OrderStatus.CANCELLED,
            OrderStatus.REJECTED,
            OrderStatus.EXPIRED,
        ]

    @property
    def fill_pct(self) -> Decimal:
        """Percentage filled."""
        if self.quantity == 0:
            return Decimal("0")
        return (self.filled_quantity / self.quantity) * Decimal("100")

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "symbol_id": self.symbol_id,
            "side": self.side.value,
            "quantity": str(self.quantity),
            "order_type": self.order_type.value,
            "limit_price": str(self.limit_price) if self.limit_price else None,
            "stop_price": str(self.stop_price) if self.stop_price else None,
            "time_in_force": self.time_in_force.value,
            "status": self.status.value,
            "filled_quantity": str(self.filled_quantity),
            "remaining_quantity": str(self.remaining_quantity),
            "avg_fill_price": str(self.avg_fill_price) if self.avg_fill_price else None,
            "commission": str(self.commission),
            "portfolio_id": self.portfolio_id,
            "strategy_name": self.strategy_name,
            "signal_name": self.signal_name,
            "client_order_id": self.client_order_id,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "filled_at": self.filled_at.isoformat() if self.filled_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
        }


@dataclass
class OrderSlice:
    """A single slice of a sliced order."""
    parent_order_id: int
    slice_number: int
    quantity: Decimal
    limit_price: Optional[Decimal]
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: Decimal = Decimal("0")
    avg_fill_price: Optional[Decimal] = None
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None


class OrderManager:
    """Manages order lifecycle and slicing."""

    def __init__(self) -> None:
        self.orders: Dict[int, Order] = {}
        self.slices: Dict[int, List[OrderSlice]] = {}
        self._next_id = 1

    def create_order(self, order: Order) -> Order:
        """Create and register a new order."""
        order.id = self._next_id
        self._next_id += 1
        order.submitted_at = datetime.utcnow()
        order.remaining_quantity = order.quantity

        # Handle slicing
        if order.slicing.method != SlicingMethod.NONE:
            self._create_slices(order)

        self.orders[order.id] = order
        return order

    def _create_slices(self, order: Order) -> None:
        """Create order slices based on slicing config."""
        slices_config = order.slicing
        slice_qty = order.quantity / slices_config.slices

        order_slices = []
        for i in range(slices_config.slices):
            # Last slice gets remainder
            qty = slice_qty if i < slices_config.slices - 1 else (
                order.quantity - slice_qty * (slices_config.slices - 1)
            )

            slice_obj = OrderSlice(
                parent_order_id=order.id,
                slice_number=i + 1,
                quantity=qty,
                limit_price=order.limit_price,
            )
            order_slices.append(slice_obj)

        self.slices[order.id] = order_slices

    def get_order(self, order_id: int) -> Optional[Order]:
        """Get order by ID."""
        return self.orders.get(order_id)

    def get_active_orders(self) -> List[Order]:
        """Get all active orders."""
        return [o for o in self.orders.values() if o.is_active]

    def update_order_fill(
        self,
        order_id: int,
        fill_qty: Decimal,
        fill_price: Decimal,
        commission: Decimal = Decimal("0"),
    ) -> Optional[Order]:
        """Update order with a fill."""
        order = self.orders.get(order_id)
        if not order:
            return None

        order.filled_quantity += fill_qty
        order.remaining_quantity -= fill_qty
        order.commission += commission

        # Calculate average fill price
        if order.avg_fill_price is None:
            order.avg_fill_price = fill_price
        else:
            total_value = order.avg_fill_price * (order.filled_quantity - fill_qty)
            total_value += fill_price * fill_qty
            order.avg_fill_price = total_value / order.filled_quantity

        # Update status
        if order.remaining_quantity <= 0:
            order.status = OrderStatus.FILLED
            order.filled_at = datetime.utcnow()
        elif order.filled_quantity > 0:
            order.status = OrderStatus.PARTIAL

        return order

    def cancel_order(self, order_id: int) -> bool:
        """Cancel an order."""
        order = self.orders.get(order_id)
        if not order or not order.is_active:
            return False

        order.status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.utcnow()
        return True

    def expire_orders(self) -> List[Order]:
        """Expire DAY orders past market close."""
        expired = []
        now = datetime.utcnow()

        for order in self.orders.values():
            if (
                order.status in [OrderStatus.PENDING, OrderStatus.OPEN, OrderStatus.PARTIAL]
                and order.time_in_force == TimeInForce.DAY
                and order.expires_at
                and now > order.expires_at
            ):
                order.status = OrderStatus.EXPIRED
                expired.append(order)

        return expired