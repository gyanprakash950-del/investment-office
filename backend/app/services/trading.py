"""Trading service for order management and execution algorithms."""

import asyncio
import logging
import uuid
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import TYPE_CHECKING
from enum import Enum
from dataclasses import dataclass

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.trading import (
    Order, Trade, OrderAlgorithm,
    OrderStatus, OrderSide, OrderType, OrderTimeInForce,
    TradeStatus, AlgorithmType,
)
from app.models.portfolio import Portfolio, Position, PositionSide
from app.models.agent import Agent
from app.schemas.trading import OrderCreate, OrderUpdate, OrderAlgorithmCreate
from app.services.cost_engine import CostEngine, calculate_total_costs
from app.services.portfolio import PortfolioService

if TYPE_CHECKING:
    from app.services.market_data import MarketDataService

logger = logging.getLogger(__name__)


class SliceStatus(str, Enum):
    """Order slice status."""
    PENDING = "pending"
    SUBMITTED = "submitted"
    FILLED = "filled"
    CANCELLED = "cancelled"


@dataclass
class OrderSlice:
    """Order slice for algorithmic execution."""
    slice_number: int
    quantity: int
    limit_price: Decimal | None
    status: SliceStatus
    submitted_at: datetime | None = None
    filled_at: datetime | None = None
    filled_quantity: int = 0
    avg_fill_price: Decimal | None = None


class TradingService:
    """Service for order management and execution."""

    def __init__(self, session: AsyncSession, market_service: "MarketDataService" | None = None):
        self.session = session
        self.market_service = market_service
        self.portfolio_service = PortfolioService(session)
        self.cost_engine = CostEngine(session)

    # Order CRUD
    async def create_order(self, data: OrderCreate, agent_id: int) -> Order:
        """Create a new order."""
        # Validate portfolio
        portfolio = await self.portfolio_service.get_portfolio(data.portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {data.portfolio_id} not found")

        # Validate agent
        stmt = select(Agent).where(Agent.id == agent_id)
        result = await self.session.execute(stmt)
        agent = result.scalar_one_or_none()
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        # Generate order ID
        order_id = f"ORD-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"

        # Calculate estimated costs
        quote = None
        if self.market_service:
            quote = await self.market_service.get_quote(data.symbol)

        price_for_cost = Decimal(str(data.limit_price or quote.price if quote else 0))
        if price_for_cost == 0:
            # Get latest price from DB
            latest_price = await self.market_service.get_latest_price(data.symbol) if self.market_service else None
            price_for_cost = latest_price or Decimal("100")  # fallback

        costs = await self.cost_engine.calculate_order_costs(
            side=data.side,
            quantity=data.quantity,
            price=price_for_cost,
            is_intraday=(data.time_in_force == OrderTimeInForce.DAY),
        )

        # Determine algorithm
        algorithm_id = data.algorithm_id
        if data.order_type in [OrderType.TWAP, OrderType.VWAP, OrderType.POV, OrderType.IS]:
            if not algorithm_id:
                # Get default algorithm for type
                algo_type_map = {
                    OrderType.TWAP: AlgorithmType.TWAP,
                    OrderType.VWAP: AlgorithmType.VWAP,
                    OrderType.POV: AlgorithmType.POV,
                    OrderType.IS: AlgorithmType.IMPLEMENTATION_SHORTFALL,
                }
                algo_type = algo_type_map.get(data.order_type)
                if algo_type:
                    stmt = select(OrderAlgorithm).where(
                        and_(
                            OrderAlgorithm.algorithm_type == algo_type,
                            OrderAlgorithm.is_active == True,
                        )
                    ).limit(1)
                    result = await self.session.execute(stmt)
                    algo = result.scalar_one_or_none()
                    if algo:
                        algorithm_id = algo.id

        order = Order(
            order_id=order_id,
            portfolio_id=data.portfolio_id,
            agent_id=agent_id,
            algorithm_id=algorithm_id,
            symbol=data.symbol.upper(),
            exchange=data.exchange,
            isin=data.isin,
            side=data.side,
            order_type=data.order_type,
            time_in_force=data.time_in_force,
            quantity=data.quantity,
            remaining_quantity=data.quantity,
            limit_price=data.limit_price,
            stop_price=data.stop_price,
            strategy_name=data.strategy_name,
            signal_id=data.signal_id,
            reasoning=data.reasoning,
            tags=data.tags,
            estimated_commission=costs.commission,
            estimated_stt=costs.stt,
            estimated_exchange_charges=costs.exchange_charges,
            estimated_sebi_fees=costs.sebi_fees,
            estimated_stamp_duty=costs.stamp_duty,
            estimated_gst=costs.gst,
            estimated_dp_charges=costs.dp_charges,
            estimated_total_cost=costs.total_cost,
            status=OrderStatus.PENDING,
        )

        self.session.add(order)
        await self.session.commit()
        await self.session.refresh(order)
        return order

    async def get_order(self, order_id: int) -> Order | None:
        """Get order by ID."""
        stmt = select(Order).where(Order.id == order_id).options(
            selectinload(Order.trades),
            selectinload(Order.algorithm),
            selectinload(Order.agent),
            selectinload(Order.portfolio),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_order_by_code(self, order_code: str) -> Order | None:
        """Get order by order_id code."""
        stmt = select(Order).where(Order.order_id == order_code).options(
            selectinload(Order.trades),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_orders(
        self,
        skip: int = 0,
        limit: int = 100,
        portfolio_id: int | None = None,
        agent_id: int | None = None,
        symbol: str | None = None,
        status: OrderStatus | None = None,
        strategy_name: str | None = None,
    ) -> list[Order]:
        """List orders with filters."""
        stmt = select(Order).options(selectinload(Order.agent), selectinload(Order.portfolio))
        if portfolio_id:
            stmt = stmt.where(Order.portfolio_id == portfolio_id)
        if agent_id:
            stmt = stmt.where(Order.agent_id == agent_id)
        if symbol:
            stmt = stmt.where(Order.symbol == symbol.upper())
        if status:
            stmt = stmt.where(Order.status == status)
        if strategy_name:
            stmt = stmt.where(Order.strategy_name == strategy_name)
        stmt = stmt.offset(skip).limit(limit).order_by(Order.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_order(self, order_id: int, data: OrderUpdate) -> Order | None:
        """Update order."""
        order = await self.get_order(order_id)
        if not order:
            return None

        # Only allow updates for pending/open orders
        if order.status not in [OrderStatus.PENDING, OrderStatus.OPEN, OrderStatus.PARTIAL]:
            raise ValueError(f"Cannot update order in status {order.status}")

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(order, field, value)

        # Recalculate remaining quantity
        if "filled_quantity" in update_data:
            order.remaining_quantity = order.quantity - order.filled_quantity
            if order.remaining_quantity == 0:
                order.status = OrderStatus.FILLED
                order.filled_at = datetime.utcnow()
            elif order.filled_quantity > 0:
                order.status = OrderStatus.PARTIAL

        order.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(order)
        return order

    async def cancel_order(self, order_id: int, reason: str = "User cancelled") -> Order | None:
        """Cancel an order."""
        order = await self.get_order(order_id)
        if not order:
            return None

        if order.status in [OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED]:
            raise ValueError(f"Cannot cancel order in status {order.status}")

        order.status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.utcnow()
        order.remaining_quantity = 0
        order.reasoning = (order.reasoning or "") + f"\nCancelled: {reason}"
        order.updated_at = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(order)
        return order

    # Order Submission & Execution
    async def submit_order(self, order_id: int) -> Order:
        """Submit order to market (simulated)."""
        order = await self.get_order(order_id)
        if not order:
            raise ValueError(f"Order {order_id} not found")

        if order.status != OrderStatus.PENDING:
            raise ValueError(f"Order must be PENDING to submit, current: {order.status}")

        # Check risk limits
        risk_check = await self.portfolio_service.check_risk_limits(order.portfolio_id)
        if risk_check["breaches"]:
            order.status = OrderStatus.REJECTED
            order.reasoning = (order.reasoning or "") + f"\nRisk breach: {risk_check['breaches']}"
            await self.session.commit()
            return order

        # For algorithmic orders, start algorithm execution
        if order.order_type in [OrderType.TWAP, OrderType.VWAP, OrderType.POV, OrderType.IS]:
            order.status = OrderStatus.OPEN
            order.submitted_at = datetime.utcnow()
            order.total_slices = await self._calculate_slices(order)
            await self.session.commit()
            # Start algorithm execution in background
            asyncio.create_task(self._execute_algorithm(order))
        else:
            # Simple market/limit order - simulate immediate fill for market orders
            if order.order_type == OrderType.MARKET:
                await self._fill_order(order, order.quantity)
            else:
                order.status = OrderStatus.OPEN
                order.submitted_at = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(order)
        return order

    async def _calculate_slices(self, order: Order) -> int:
        """Calculate number of slices for algorithmic order."""
        if order.algorithm_id:
            algo = await self.session.get(OrderAlgorithm, order.algorithm_id)
            if algo and algo.parameters:
                slice_size_pct = algo.parameters.get("slice_size_pct", 10)
                return max(1, min(100, int(100 / slice_size_pct)))
        return 10  # Default 10 slices

    async def _execute_algorithm(self, order: Order) -> None:
        """Execute algorithmic order (TWAP, VWAP, POV, IS)."""
        try:
            if order.order_type == OrderType.TWAP:
                await self._execute_twap(order)
            elif order.order_type == OrderType.VWAP:
                await self._execute_vwap(order)
            elif order.order_type == OrderType.POV:
                await self._execute_pov(order)
            elif order.order_type == OrderType.IS:
                await self._execute_implementation_shortfall(order)
        except Exception as e:
            logger.error(f"Algorithm execution failed for order {order.order_id}: {e}")
            order.status = OrderStatus.REJECTED
            order.reasoning = (order.reasoning or "") + f"\nAlgorithm error: {str(e)}"
            await self.session.commit()

    async def _execute_twap(self, order: Order) -> None:
        """Execute TWAP (Time-Weighted Average Price) algorithm."""
        algo = await self.session.get(OrderAlgorithm, order.algorithm_id)
        duration_minutes = algo.parameters.get("duration_minutes", 60) if algo else 60
        slice_size_pct = algo.parameters.get("slice_size_pct", 10) if algo else 10
        randomization_pct = algo.parameters.get("randomization_pct", 20) if algo else 20

        total_slices = max(1, int(100 / slice_size_pct))
        slice_quantity = max(1, order.quantity // total_slices)
        interval_seconds = (duration_minutes * 60) / total_slices

        for i in range(total_slices):
            if order.status in [OrderStatus.CANCELLED, OrderStatus.REJECTED]:
                break

            # Calculate slice quantity (last slice gets remainder)
            qty = slice_quantity if i < total_slices - 1 else order.remaining_quantity
            if qty <= 0:
                break

            # Add randomization
            import random
            randomization = random.uniform(-randomization_pct, randomization_pct) / 100
            qty = int(qty * (1 + randomization))
            qty = max(1, min(qty, order.remaining_quantity))

            # Create child order
            child_order = Order(
                order_id=f"{order.order_id}-S{i+1:03d}",
                portfolio_id=order.portfolio_id,
                agent_id=order.agent_id,
                algorithm_id=order.algorithm_id,
                symbol=order.symbol,
                exchange=order.exchange,
                side=order.side,
                order_type=OrderType.MARKET,
                time_in_force=OrderTimeInForce.IOC,
                quantity=qty,
                remaining_quantity=qty,
                strategy_name=order.strategy_name,
                signal_id=order.signal_id,
                parent_order_id=order.id,
                slice_number=i + 1,
                total_slices=total_slices,
                status=OrderStatus.PENDING,
            )
            self.session.add(child_order)
            await self.session.commit()

            # Submit child order
            child_order.status = OrderStatus.OPEN
            child_order.submitted_at = datetime.utcnow()
            await self.session.commit()

            # Simulate fill (in production, send to broker)
            await self._fill_order(child_order, qty)

            # Update parent order
            order.filled_quantity += qty
            order.remaining_quantity -= qty
            if order.filled_quantity > 0:
                order.status = OrderStatus.PARTIAL if order.remaining_quantity > 0 else OrderStatus.FILLED
            order.updated_at = datetime.utcnow()
            await self.session.commit()

            # Wait for next slice
            if i < total_slices - 1:
                await asyncio.sleep(interval_seconds)

        if order.remaining_quantity == 0:
            order.status = OrderStatus.FILLED
            order.filled_at = datetime.utcnow()
            await self.session.commit()

    async def _execute_vwap(self, order: Order) -> None:
        """Execute VWAP (Volume-Weighted Average Price) algorithm."""
        algo = await self.session.get(OrderAlgorithm, order.algorithm_id)
        participation_rate = algo.parameters.get("participation_rate", 0.1) if algo else 0.1

        # Simplified VWAP - participate at fixed rate of market volume
        # In production, use historical volume profile
        total_slices = 20
        slice_quantity = max(1, order.quantity // total_slices)

        for i in range(total_slices):
            if order.status in [OrderStatus.CANCELLED, OrderStatus.REJECTED]:
                break

            qty = slice_quantity if i < total_slices - 1 else order.remaining_quantity
            if qty <= 0:
                break

            child_order = Order(
                order_id=f"{order.order_id}-S{i+1:03d}",
                portfolio_id=order.portfolio_id,
                agent_id=order.agent_id,
                algorithm_id=order.algorithm_id,
                symbol=order.symbol,
                exchange=order.exchange,
                side=order.side,
                order_type=OrderType.MARKET,
                time_in_force=OrderTimeInForce.IOC,
                quantity=qty,
                remaining_quantity=qty,
                strategy_name=order.strategy_name,
                parent_order_id=order.id,
                slice_number=i + 1,
                total_slices=total_slices,
                status=OrderStatus.PENDING,
            )
            self.session.add(child_order)
            await self.session.commit()

            child_order.status = OrderStatus.OPEN
            child_order.submitted_at = datetime.utcnow()
            await self.session.commit()

            await self._fill_order(child_order, qty)

            order.filled_quantity += qty
            order.remaining_quantity -= qty
            if order.filled_quantity > 0:
                order.status = OrderStatus.PARTIAL if order.remaining_quantity > 0 else OrderStatus.FILLED
            order.updated_at = datetime.utcnow()
            await self.session.commit()

            # Wait based on volume participation
            await asyncio.sleep(300)  # 5 minutes between slices

        if order.remaining_quantity == 0:
            order.status = OrderStatus.FILLED
            order.filled_at = datetime.utcnow()
            await self.session.commit()

    async def _execute_pov(self, order: Order) -> None:
        """Execute POV (Percentage of Volume) algorithm."""
        # Similar to VWAP but adaptive to real-time volume
        await self._execute_vwap(order)  # Simplified implementation

    async def _execute_implementation_shortfall(self, order: Order) -> None:
        """Execute Implementation Shortfall algorithm."""
        # Balances urgency vs market impact
        # Simplified: front-load execution with decreasing size
        algo = await self.session.get(OrderAlgorithm, order.algorithm_id)
        urgency = algo.parameters.get("urgency", 0.5) if algo else 0.5

        total_slices = 10
        # Front-loaded: larger slices early
        for i in range(total_slices):
            if order.status in [OrderStatus.CANCELLED, OrderStatus.REJECTED]:
                break

            # Decreasing slice size
            weight = (total_slices - i) / total_slices
            qty = max(1, int(order.quantity * weight / sum(range(1, total_slices + 1))))
            qty = min(qty, order.remaining_quantity)
            if qty <= 0:
                break

            child_order = Order(
                order_id=f"{order.order_id}-S{i+1:03d}",
                portfolio_id=order.portfolio_id,
                agent_id=order.agent_id,
                algorithm_id=order.algorithm_id,
                symbol=order.symbol,
                exchange=order.exchange,
                side=order.side,
                order_type=OrderType.MARKET,
                time_in_force=OrderTimeInForce.IOC,
                quantity=qty,
                remaining_quantity=qty,
                strategy_name=order.strategy_name,
                parent_order_id=order.id,
                slice_number=i + 1,
                total_slices=total_slices,
                status=OrderStatus.PENDING,
            )
            self.session.add(child_order)
            await self.session.commit()

            child_order.status = OrderStatus.OPEN
            child_order.submitted_at = datetime.utcnow()
            await self.session.commit()

            await self._fill_order(child_order, qty)

            order.filled_quantity += qty
            order.remaining_quantity -= qty
            if order.filled_quantity > 0:
                order.status = OrderStatus.PARTIAL if order.remaining_quantity > 0 else OrderStatus.FILLED
            order.updated_at = datetime.utcnow()
            await self.session.commit()

            await asyncio.sleep(60 * (1 + i))  # Increasing intervals

        if order.remaining_quantity == 0:
            order.status = OrderStatus.FILLED
            order.filled_at = datetime.utcnow()
            await self.session.commit()

    async def _fill_order(self, order: Order, fill_quantity: int) -> Trade:
        """Simulate order fill and create trade."""
        # Get current market price
        price = Decimal("0")
        if self.market_service:
            quote = await self.market_service.get_quote(order.symbol)
            if quote:
                price = Decimal(str(quote.price))

        if price == 0:
            # Fallback to limit price or last known price
            price = Decimal(str(order.limit_price or 0))
            if price == 0:
                latest = await self.market_service.get_latest_price(order.symbol) if self.market_service else None
                price = latest or Decimal("100")

        # For market orders, use current price
        # For limit orders, check if limit is met
        if order.order_type == OrderType.LIMIT and order.limit_price:
            limit = Decimal(str(order.limit_price))
            if order.side == OrderSide.BUY and price > limit:
                raise ValueError("Limit price not met for buy order")
            if order.side == OrderSide.SELL and price < limit:
                raise ValueError("Limit price not met for sell order")

        # Calculate actual costs
        gross_value = price * fill_quantity
        costs = calculate_total_costs(
            gross_value=float(gross_value),
            side=order.side.value,
            is_intraday=(order.time_in_force == OrderTimeInForce.DAY),
        )

        # Create trade
        trade = Trade(
            trade_id=f"TRD-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}",
            order_id=order.id,
            portfolio_id=order.portfolio_id,
            symbol=order.symbol,
            exchange=order.exchange,
            isin=order.isin,
            side=order.side,
            quantity=fill_quantity,
            price=price,
            gross_value=gross_value,
            commission=Decimal(str(costs["commission"])),
            stt=Decimal(str(costs["stt"])),
            exchange_charges=Decimal(str(costs["exchange_charges"])),
            sebi_fees=Decimal(str(costs["sebi_fees"])),
            stamp_duty=Decimal(str(costs["stamp_duty"])),
            gst=Decimal(str(costs["gst"])),
            dp_charges=Decimal(str(costs["dp_charges"])),
            total_costs=Decimal(str(costs["total_cost"])),
            net_value=Decimal(str(costs["net_value"])),
            strategy_name=order.strategy_name,
            trade_timestamp=datetime.utcnow(),
            status=TradeStatus.EXECUTED,
            is_intraday=(order.time_in_force == OrderTimeInForce.DAY),
        )
        self.session.add(trade)

        # Update order
        order.filled_quantity += fill_quantity
        order.remaining_quantity -= fill_quantity

        # Update average fill price
        if order.avg_fill_price:
            total_filled = order.filled_quantity
            prev_filled = total_filled - fill_quantity
            order.avg_fill_price = (
                (order.avg_fill_price * prev_filled + price * fill_quantity) / total_filled
            ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        else:
            order.avg_fill_price = price

        if order.remaining_quantity == 0:
            order.status = OrderStatus.FILLED
            order.filled_at = datetime.utcnow()
        elif order.filled_quantity > 0:
            order.status = OrderStatus.PARTIAL

        order.updated_at = datetime.utcnow()

        # Update actual costs on order
        order.actual_commission += trade.commission
        order.actual_stt += trade.stt
        order.actual_exchange_charges += trade.exchange_charges
        order.actual_sebi_fees += trade.sebi_fees
        order.actual_stamp_duty += trade.stamp_duty
        order.actual_gst += trade.gst
        order.actual_dp_charges += trade.dp_charges
        order.actual_total_cost += trade.total_costs

        await self.session.commit()

        # Update portfolio position
        await self._update_position_from_trade(trade)

        return trade

    async def _update_position_from_trade(self, trade: Trade) -> None:
        """Update portfolio position from executed trade."""
        portfolio_id = trade.portfolio_id
        symbol = trade.symbol
        side = trade.side
        quantity = trade.quantity
        price = trade.price
        costs = {
            "commission": float(trade.commission),
            "stt": float(trade.stt),
            "stamp_duty": float(trade.stamp_duty),
        }

        if side == OrderSide.BUY:
            pos_side = PositionSide.LONG
        else:
            pos_side = PositionSide.SHORT

        await self.portfolio_service.adjust_position(
            portfolio_id=portfolio_id,
            symbol=symbol,
            quantity_change=quantity,
            price=float(price),
            side=pos_side,
            costs=costs,
        )

    # Algorithm Management
    async def create_algorithm(self, data: OrderAlgorithmCreate) -> OrderAlgorithm:
        """Create execution algorithm."""
        algo = OrderAlgorithm(
            name=data.name,
            algorithm_type=data.algorithm_type,
            parameters=data.parameters,
            is_active=data.is_active,
        )
        self.session.add(algo)
        await self.session.commit()
        await self.session.refresh(algo)
        return algo

    async def get_algorithm(self, algorithm_id: int) -> OrderAlgorithm | None:
        return await self.session.get(OrderAlgorithm, algorithm_id)

    async def list_algorithms(self, active_only: bool = True) -> list[OrderAlgorithm]:
        stmt = select(OrderAlgorithm)
        if active_only:
            stmt = stmt.where(OrderAlgorithm.is_active == True)
        stmt = stmt.order_by(OrderAlgorithm.name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_algorithm(self, algorithm_id: int, data: dict) -> OrderAlgorithm | None:
        algo = await self.get_algorithm(algorithm_id)
        if not algo:
            return None
        for key, value in data.items():
            if hasattr(algo, key):
                setattr(algo, key, value)
        algo.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(algo)
        return algo

    # Trade Queries
    async def get_trade(self, trade_id: int) -> Trade | None:
        stmt = select(Trade).where(Trade.id == trade_id).options(
            selectinload(Trade.order),
            selectinload(Trade.portfolio),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_trades(
        self,
        skip: int = 0,
        limit: int = 100,
        portfolio_id: int | None = None,
        symbol: str | None = None,
        strategy_name: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[Trade]:
        stmt = select(Trade).options(selectinload(Trade.order), selectinload(Trade.portfolio))
        if portfolio_id:
            stmt = stmt.where(Trade.portfolio_id == portfolio_id)
        if symbol:
            stmt = stmt.where(Trade.symbol == symbol.upper())
        if strategy_name:
            stmt = stmt.where(Trade.strategy_name == strategy_name)
        if start_date:
            stmt = stmt.where(Trade.trade_timestamp >= start_date)
        if end_date:
            stmt = stmt.where(Trade.trade_timestamp <= end_date)
        stmt = stmt.offset(skip).limit(limit).order_by(Trade.trade_timestamp.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())