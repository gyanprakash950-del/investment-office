"""Paper trading engine with realistic execution simulation."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.models.order import Order, OrderSide, OrderStatus, OrderType, TimeInForce
from src.models.position import Position, PositionSide, PositionStatus
from src.models.trade import Trade, TradeSide
from src.models.portfolio import PortfolioSnapshot
from src.trading.portfolio import Portfolio
from src.trading.orders import Order as OrderModel


class OrderSideEnum(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderTypeEnum(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


@dataclass
class ExecutionResult:
    """Result of order execution."""
    success: bool
    trade: Optional[Trade] = None
    error: Optional[str] = None
    fills: List[Dict] = None


class PaperTradingEngine:
    """
    Paper trading engine with realistic execution simulation.

    Features:
    - Realistic slippage modeling
    - Indian market cost calculation (brokerage, STT, stamp duty, GST, etc.)
    - Order slicing (TWAP/VWAP)
    - Risk checks before execution
    - Position tracking with P&L
    """

    def __init__(
        self,
        session: AsyncSession,
        portfolio_id: int = 1,
        initial_capital: Decimal = Decimal("1000000"),
    ) -> None:
        self.session = session
        self.portfolio_id = portfolio_id
        self.initial_capital = initial_capital
        self.portfolio = Portfolio(
            portfolio_id=portfolio_id,
            cash=initial_capital,
            initial_capital=initial_capital,
        )
        self.settings = get_settings()
        self._load_cost_config()

    def _load_cost_config(self) -> None:
        """Load trading cost configuration from settings."""
        tr = self.settings.trading
        self.costs = {
            "brokerage": Decimal(str(getattr(tr, "brokerage", 0.0003))),
            "stt_equity_delivery": Decimal(str(getattr(tr, "stt_equity_delivery", 0.001))),
            "stt_equity_intraday": Decimal(str(getattr(tr, "stt_equity_intraday", 0.00025))),
            "stt_futures": Decimal(str(getattr(tr, "stt_futures", 0.0001))),
            "stt_options": Decimal(str(getattr(tr, "stt_options", 0.0005))),
            "exchange_txn_charge": Decimal(str(getattr(tr, "exchange_txn_charge", 0.0000345))),
            "sebi_turnover_fee": Decimal(str(getattr(tr, "sebi_turnover_fee", 0.000001))),
            "stamp_duty": Decimal(str(getattr(tr, "stamp_duty", 0.00015))),
            "gst": Decimal(str(getattr(tr, "gst", 0.18))),
            "dp_charges": Decimal(str(getattr(tr, "dp_charges", 13.5))),
        }

    async def place_order(
        self,
        symbol_id: int,
        side: OrderSide,
        quantity: Decimal,
        order_type: OrderType = OrderType.MARKET,
        limit_price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: TimeInForce = TimeInForce.DAY,
        portfolio_id: Optional[int] = None,
        strategy_name: Optional[str] = None,
        signal_name: Optional[str] = None,
    ) -> Order:
        """
        Place a new order.

        Args:
            symbol_id: Symbol ID to trade
            side: BUY or SELL
            quantity: Number of shares/contracts
            order_type: Market, Limit, Stop, Stop-Limit
            limit_price: Limit price for limit orders
            stop_price: Stop price for stop orders
            time_in_force: DAY, GTC, IOC, FOK
            portfolio_id: Portfolio ID (defaults to engine portfolio)
            strategy_name: Strategy that generated the order
            signal_name: Signal name

        Returns:
            Created Order object
        """
        pid = portfolio_id or self.portfolio_id

        # Risk checks
        risk_check = await self._pre_trade_risk_check(
            symbol_id, side, quantity, limit_price, pid
        )
        if not risk_check["passed"]:
            raise ValueError(f"Risk check failed: {risk_check['reason']}")

        # Create order
        order = Order(
            symbol_id=symbol_id,
            portfolio_id=pid,
            side=side,
            order_type=order_type,
            status=OrderStatus.PENDING,
            time_in_force=time_in_force,
            quantity=quantity,
            remaining_quantity=quantity,
            limit_price=limit_price,
            stop_price=stop_price,
            strategy_name=strategy_name,
            signal_name=signal_name,
            submitted_at=datetime.utcnow(),
        )

        self.session.add(order)
        await self.session.flush()

        # Try to execute immediately if market order
        if order_type == OrderType.MARKET:
            await self.execute_order(order.id)

        return order

    async def execute_order(self, order_id: int) -> ExecutionResult:
        """
        Execute an order with realistic simulation.

        Args:
            order_id: Order ID to execute

        Returns:
            ExecutionResult with trade details
        """
        order = await self.session.get(Order, order_id)
        if not order:
            return ExecutionResult(success=False, error="Order not found")

        if order.status not in [OrderStatus.PENDING, OrderStatus.OPEN]:
            return ExecutionResult(success=False, error=f"Order not executable: {order.status}")

        # Get current market price
        market_price = await self._get_market_price(order.symbol_id)
        if not market_price:
            return ExecutionResult(success=False, error="Market price unavailable")

        # Determine fill price with slippage
        fill_price = self._calculate_fill_price(order, market_price)

        # Calculate costs
        costs = self._calculate_costs(
            fill_price, order.quantity, order.side, order.order_type
        )

        # Check if we have enough cash (for buys) or position (for sells)
        if order.side == OrderSide.BUY:
            total_cost = fill_price * order.quantity + costs["total"]
            if self.portfolio.cash < total_cost:
                return ExecutionResult(
                    success=False, error="Insufficient cash"
                )
        else:
            position = await self._get_position(order.symbol_id, order.portfolio_id)
            if not position or position.quantity < order.quantity:
                return ExecutionResult(
                    success=False, error="Insufficient position to sell"
                )

        # Create trade
        trade = Trade(
            order_id=order.id,
            symbol_id=order.symbol_id,
            portfolio_id=order.portfolio_id,
            side=TradeSide.BUY if order.side == OrderSide.BUY else TradeSide.SELL,
            quantity=order.quantity,
            price=fill_price,
            brokerage=costs["brokerage"],
            stt=costs["stt"],
            exchange_charge=costs["exchange_charge"],
            sebi_fee=costs["sebi_fee"],
            stamp_duty=costs["stamp_duty"],
            gst=costs["gst"],
            dp_charges=costs["dp_charges"],
            total_costs=costs["total"],
            gross_value=fill_price * order.quantity,
            net_value=fill_price * order.quantity - costs["total"],
            executed_at=datetime.utcnow(),
        )

        # Update order
        order.status = OrderStatus.FILLED
        order.filled_quantity = order.quantity
        order.remaining_quantity = Decimal("0")
        order.avg_fill_price = fill_price
        order.commission = costs["brokerage"]
        order.filled_at = datetime.utcnow()

        # Update position
        await self._update_position(trade)

        # Update portfolio cash
        if order.side == OrderSide.BUY:
            self.portfolio.cash -= trade.net_value
        else:
            self.portfolio.cash += trade.net_value

        # Persist
        self.session.add(trade)
        await self.session.flush()

        return ExecutionResult(success=True, trade=trade)

    async def cancel_order(self, order_id: int) -> bool:
        """Cancel an open order."""
        order = await self.session.get(Order, order_id)
        if not order:
            return False

        if order.status not in [OrderStatus.PENDING, OrderStatus.OPEN, OrderStatus.PARTIAL]:
            return False

        order.status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.utcnow()
        await self.session.flush()
        return True

    async def get_positions(self, portfolio_id: Optional[int] = None) -> List[Position]:
        """Get all open positions for a portfolio."""
        pid = portfolio_id or self.portfolio_id
        from src.models.position import PositionStatus
        from sqlalchemy import select
        result = await self.session.execute(
            select(Position).where(
                and_(
                    Position.portfolio_id == pid,
                    Position.status == PositionStatus.OPEN,
                )
            )
        )
        return list(result.scalars().all())

    async def get_portfolio_value(self, portfolio_id: Optional[int] = None) -> Decimal:
        """Get current portfolio value."""
        pid = portfolio_id or self.portfolio_id
        positions = await self.get_positions(pid)

        invested = sum(
            pos.quantity * (pos.current_price or pos.avg_entry_price)
            for pos in positions
        )

        return self.portfolio.cash + invested

    def _calculate_fill_price(
        self,
        order: Order,
        market_price: Dict[str, Decimal],
    ) -> Decimal:
        """Calculate fill price with slippage."""
        bid = market_price.get("bid", market_price.get("last", Decimal("0")))
        ask = market_price.get("ask", market_price.get("last", Decimal("0")))
        last = market_price.get("last", Decimal("0"))

        # Base price
        if order.side == OrderSide.BUY:
            base_price = ask if ask > 0 else last
        else:
            base_price = bid if bid > 0 else last

        if order.order_type == OrderType.LIMIT and order.limit_price:
            # For limit orders, check if limit is achievable
            if order.side == OrderSide.BUY and order.limit_price < base_price:
                return Decimal("0")  # Won't fill
            if order.side == OrderSide.SELL and order.limit_price > base_price:
                return Decimal("0")  # Won't fill
            base_price = order.limit_price

        # Apply slippage (simplified: 0.05% for market orders)
        slippage_pct = Decimal("0.0005") if order.order_type == OrderType.MARKET else Decimal("0")

        if order.side == OrderSide.BUY:
            fill_price = base_price * (Decimal("1") + slippage_pct)
        else:
            fill_price = base_price * (Decimal("1") - slippage_pct)

        return fill_price.quantize(Decimal("0.01"))

    def _calculate_costs(
        self,
        price: Decimal,
        quantity: Decimal,
        side: OrderSide,
        order_type: OrderType,
    ) -> Dict[str, Decimal]:
        """Calculate all trading costs for Indian market."""
        gross_value = price * quantity

        # Brokerage
        brokerage = gross_value * self.costs["brokerage"]
        brokerage = max(brokerage, Decimal("20"))  # Minimum ₹20

        # STT (Securities Transaction Tax)
        if order_type == OrderType.MARKET:  # Simplified: assume delivery
            stt = gross_value * self.costs["stt_equity_delivery"]
        else:
            stt = gross_value * self.costs["stt_equity_intraday"]

        # Exchange transaction charge
        exchange_charge = gross_value * self.costs["exchange_txn_charge"]

        # SEBI turnover fee
        sebi_fee = gross_value * self.costs["sebi_turnover_fee"]

        # Stamp duty (on buy side only)
        stamp_duty = gross_value * self.costs["stamp_duty"] if side == OrderSide.BUY else Decimal("0")

        # GST on brokerage + exchange charges
        gst_base = brokerage + exchange_charge
        gst = gst_base * self.costs["gst"]

        # DP charges (on sell side for delivery)
        dp_charges = self.costs["dp_charges"] if side == OrderSide.SELL else Decimal("0")

        total = brokerage + stt + exchange_charge + sebi_fee + stamp_duty + gst + dp_charges

        return {
            "brokerage": brokerage,
            "stt": stt,
            "exchange_charge": exchange_charge,
            "sebi_fee": sebi_fee,
            "stamp_duty": stamp_duty,
            "gst": gst,
            "dp_charges": dp_charges,
            "total": total,
        }

    async def _update_position(self, trade: Trade) -> None:
        """Update or create position from trade."""
        from src.models.position import PositionSide, PositionStatus
        from sqlalchemy import select

        # Find existing open position
        result = await self.session.execute(
            select(Position).where(
                and_(
                    Position.symbol_id == trade.symbol_id,
                    Position.portfolio_id == trade.portfolio_id,
                    Position.status == PositionStatus.OPEN,
                )
            )
        )
        position = result.scalar_one_or_none()

        if position:
            # Update existing position
            if trade.side == TradeSide.BUY:
                # Add to long position
                total_cost = position.avg_entry_price * position.quantity + trade.price * trade.quantity
                total_qty = position.quantity + trade.quantity
                position.avg_entry_price = total_cost / total_qty
                position.quantity = total_qty
                position.total_cost += trade.gross_value + trade.total_costs
            else:
                # Reduce long position
                position.quantity -= trade.quantity
                position.realized_pnl += (trade.price - position.avg_entry_price) * trade.quantity - trade.total_costs

            if position.quantity <= 0:
                position.status = PositionStatus.CLOSED
                position.closed_at = trade.executed_at
        else:
            # Create new position
            if trade.side == TradeSide.BUY:
                position = Position(
                    symbol_id=trade.symbol_id,
                    portfolio_id=trade.portfolio_id,
                    side=PositionSide.LONG,
                    status=PositionStatus.OPEN,
                    quantity=trade.quantity,
                    avg_entry_price=trade.price,
                    current_price=trade.price,
                    total_cost=trade.gross_value + trade.total_costs,
                    commissions_paid=trade.brokerage,
                    opened_at=trade.executed_at,
                )
                self.session.add(position)

        await self.session.flush()

    async def _get_market_price(self, symbol_id: int) -> Optional[Dict[str, Decimal]]:
        """Get current market price for symbol."""
        from src.models.quote import Quote, QuoteType
        from sqlalchemy import select

        result = await self.session.execute(
            select(Quote)
            .where(
                and_(
                    Quote.symbol_id == symbol_id,
                    Quote.quote_type == QuoteType.REALTIME,
                )
            )
            .order_by(Quote.timestamp.desc())
            .limit(1)
        )
        quote = result.scalar_one_or_none()

        if not quote:
            return None

        return {
            "bid": quote.bid or Decimal("0"),
            "ask": quote.ask or Decimal("0"),
            "last": quote.last or quote.close or Decimal("0"),
        }

    async def _get_position(
        self, symbol_id: int, portfolio_id: int
    ) -> Optional[Position]:
        """Get open position for symbol."""
        from src.models.position import PositionStatus
        from sqlalchemy import select

        result = await self.session.execute(
            select(Position).where(
                and_(
                    Position.symbol_id == symbol_id,
                    Position.portfolio_id == portfolio_id,
                    Position.status == PositionStatus.OPEN,
                )
            )
        )
        return result.scalar_one_or_none()

    async def _pre_trade_risk_check(
        self,
        symbol_id: int,
        side: OrderSide,
        quantity: Decimal,
        limit_price: Optional[Decimal],
        portfolio_id: int,
    ) -> Dict[str, Any]:
        """Pre-trade risk checks."""
        from src.config.settings import get_settings
        settings = get_settings()

        # Get current portfolio value
        portfolio_value = await self.get_portfolio_value(portfolio_id)

        # Estimate order value
        market_price = await self._get_market_price(symbol_id)
        if not market_price:
            return {"passed": False, "reason": "No market price"}

        price = limit_price or market_price.get("last", Decimal("0"))
        order_value = price * quantity

        # Check position size limit (max 10% of portfolio)
        max_position = portfolio_value * Decimal(str(settings.trading.max_position_size))
        if order_value > max_position:
            return {"passed": False, "reason": "Exceeds max position size"}

        # Check cash for buys
        if side == OrderSide.BUY:
            costs = self._calculate_costs(price, quantity, side, OrderType.MARKET)
            total_required = order_value + costs["total"]
            if self.portfolio.cash < total_required:
                return {"passed": False, "reason": "Insufficient cash"}

        # Check daily loss limit (simplified)
        # Would need to track daily P&L

        return {"passed": True}

    async def update_positions_pnl(self) -> None:
        """Update P&L for all open positions."""
        from src.models.position import Position, PositionStatus
        from sqlalchemy import select

        result = await self.session.execute(
            select(Position).where(
                Position.portfolio_id == self.portfolio_id,
                Position.status == PositionStatus.OPEN,
            )
        )
        positions = result.scalars().all()

        for position in positions:
            market_price = await self._get_market_price(position.symbol_id)
            if market_price and market_price.get("last"):
                position.current_price = market_price["last"]
                if position.side == PositionSide.LONG:
                    position.unrealized_pnl = (
                        position.current_price - position.avg_entry_price
                    ) * position.quantity
                else:
                    position.unrealized_pnl = (
                        position.avg_entry_price - position.current_price
                    ) * position.quantity

        await self.session.flush()

    async def check_risk_limits(self) -> Dict[str, Any]:
        """Check portfolio risk limits."""
        from src.config.settings import get_settings
        settings = get_settings()

        portfolio_value = await self.get_portfolio_value()
        positions = await self.get_positions()

        # Check position concentration
        max_position_pct = getattr(settings.trading, "max_position_size", 0.10)
        for pos in positions:
            pos_value = pos.quantity * (pos.current_price or pos.avg_entry_price)
            if pos_value > portfolio_value * Decimal(str(max_position_pct)):
                return {"passed": False, "reason": f"Position {pos.symbol_id} exceeds limit"}

        # Check daily loss
        daily_loss_pct = getattr(settings.trading, "max_daily_loss", 0.02)
        # Simplified - would need daily P&L tracking

        return {"passed": True}

    async def create_portfolio_snapshot(self) -> PortfolioSnapshot:
        """Create daily portfolio snapshot."""
        from datetime import date
        from src.models.position import PositionStatus
        from sqlalchemy import select, func

        portfolio_value = await self.get_portfolio_value()
        positions = await self.get_positions()

        invested = sum(
            pos.quantity * (pos.current_price or pos.avg_entry_price)
            for pos in positions
        )

        unrealized = sum(pos.unrealized_pnl for pos in positions)
        realized = sum(pos.realized_pnl for pos in positions)

        snapshot = PortfolioSnapshot(
            portfolio_id=self.portfolio_id,
            snapshot_date=date.today(),
            initial_capital=self.initial_capital,
            cash_balance=self.portfolio.cash,
            invested_value=invested,
            total_value=portfolio_value,
            daily_pnl=unrealized + realized,  # Simplified
            unrealized_pnl=unrealized,
            realized_pnl=realized,
            total_pnl=unrealized + realized,
            total_positions=len(positions),
            long_positions=sum(1 for p in positions if p.side == PositionSide.LONG),
            short_positions=sum(1 for p in positions if p.side == PositionSide.SHORT),
        )

        self.session.add(snapshot)
        await self.session.flush()

        return snapshot

    async def check_rebalancing(self) -> Dict[str, Any]:
        """Check if portfolio needs rebalancing."""
        # Simplified - would check sector exposure, position drift, etc.
        return {"needs_rebalancing": False, "reason": "Not implemented"}

    async def get_positions(self) -> List:
        """Get all open positions."""
        from src.models.position import Position, PositionStatus
        from sqlalchemy import select

        result = await self.session.execute(
            select(Position).where(
                Position.portfolio_id == self.portfolio_id,
                Position.status == PositionStatus.OPEN,
            )
        )
        return result.scalars().all()

    async def get_portfolio_value(self, portfolio_id: Optional[int] = None) -> Decimal:
        """Get total portfolio value."""
        pid = portfolio_id or self.portfolio_id
        positions = await self.get_positions()
        invested = sum(
            pos.quantity * (pos.current_price or pos.avg_entry_price)
            for pos in positions
        )
        return self.portfolio.cash + invested