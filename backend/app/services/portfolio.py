"""Portfolio service for managing portfolios and positions."""

import logging
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.portfolio import Portfolio, Position, PortfolioStatus, PositionSide
from app.models.trading import Order, Trade, OrderSide, OrderStatus
from app.schemas.portfolio import PortfolioCreate, PortfolioUpdate, PositionCreate, PositionUpdate
from app.services.cost_engine import CostEngine, calculate_total_costs

if TYPE_CHECKING:
    from app.models.agent import Agent

logger = logging.getLogger(__name__)


class PortfolioService:
    """Service for portfolio and position management."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.cost_engine = CostEngine(session)

    # Portfolio CRUD
    async def create_portfolio(self, data: PortfolioCreate, manager_id: int | None = None) -> Portfolio:
        """Create a new portfolio."""
        portfolio = Portfolio(
            portfolio_id=data.portfolio_id,
            name=data.name,
            description=data.description,
            manager_id=manager_id or data.manager_id,
            benchmark=data.benchmark,
            initial_capital=data.initial_capital,
            cash_balance=data.initial_capital,
            max_position_size_pct=data.max_position_size_pct,
            max_sector_exposure_pct=data.max_sector_exposure_pct,
            max_leverage=data.max_leverage,
            stop_loss_pct=data.stop_loss_pct,
            status=PortfolioStatus.ACTIVE,
        )
        self.session.add(portfolio)
        await self.session.commit()
        await self.session.refresh(portfolio)
        return portfolio

    async def get_portfolio(self, portfolio_id: int) -> Portfolio | None:
        """Get portfolio by ID."""
        stmt = select(Portfolio).where(Portfolio.id == portfolio_id).options(
            selectinload(Portfolio.positions),
            selectinload(Portfolio.manager),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_portfolio_by_code(self, portfolio_code: str) -> Portfolio | None:
        """Get portfolio by portfolio_id code."""
        stmt = select(Portfolio).where(Portfolio.portfolio_id == portfolio_code).options(
            selectinload(Portfolio.positions),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_portfolios(
        self,
        skip: int = 0,
        limit: int = 100,
        status: PortfolioStatus | None = None,
        manager_id: int | None = None,
    ) -> list[Portfolio]:
        """List portfolios with filters."""
        stmt = select(Portfolio).options(selectinload(Portfolio.manager))
        if status:
            stmt = stmt.where(Portfolio.status == status)
        if manager_id:
            stmt = stmt.where(Portfolio.manager_id == manager_id)
        stmt = stmt.offset(skip).limit(limit).order_by(Portfolio.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_portfolio(self, portfolio_id: int, data: PortfolioUpdate) -> Portfolio | None:
        """Update portfolio."""
        portfolio = await self.get_portfolio(portfolio_id)
        if not portfolio:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(portfolio, field, value)

        portfolio.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(portfolio)
        return portfolio

    async def delete_portfolio(self, portfolio_id: int) -> bool:
        """Delete portfolio (only if no positions)."""
        portfolio = await self.get_portfolio(portfolio_id)
        if not portfolio:
            return False

        # Check for open positions
        stmt = select(func.count(Position.id)).where(
            and_(Position.portfolio_id == portfolio_id, Position.quantity > 0)
        )
        result = await self.session.execute(stmt)
        if result.scalar() > 0:
            raise ValueError("Cannot delete portfolio with open positions")

        await self.session.delete(portfolio)
        await self.session.commit()
        return True

    # Portfolio Calculations
    async def recalculate_portfolio(self, portfolio_id: int) -> Portfolio:
        """Recalculate portfolio values from positions and trades."""
        portfolio = await self.get_portfolio(portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        # Get all positions
        stmt = select(Position).where(
            and_(Position.portfolio_id == portfolio_id, Position.quantity > 0)
        )
        result = await self.session.execute(stmt)
        positions = list(result.scalars().all())

        # Calculate totals
        invested_value = Decimal("0")
        unrealized_pnl = Decimal("0")
        realized_pnl = Decimal("0")

        for pos in positions:
            market_value = Decimal(str(pos.quantity)) * Decimal(str(pos.current_price))
            invested_value += market_value
            unrealized_pnl += Decimal(str(pos.unrealized_pnl))
            realized_pnl += Decimal(str(pos.realized_pnl))

        # Get cash balance from trades
        stmt = select(
            func.coalesce(func.sum(Trade.net_value), 0)
        ).where(
            and_(
                Trade.portfolio_id == portfolio_id,
                Trade.side == OrderSide.SELL,
            )
        )
        result = await self.session.execute(stmt)
        sells = Decimal(str(result.scalar() or 0))

        stmt = select(
            func.coalesce(func.sum(Trade.net_value), 0)
        ).where(
            and_(
                Trade.portfolio_id == portfolio_id,
                Trade.side == OrderSide.BUY,
            )
        )
        result = await self.session.execute(stmt)
        buys = Decimal(str(result.scalar() or 0))

        cash_balance = portfolio.initial_capital + sells - buys

        # Update portfolio
        portfolio.cash_balance = cash_balance
        portfolio.invested_value = invested_value
        portfolio.total_value = cash_balance + invested_value
        portfolio.unrealized_pnl = unrealized_pnl
        portfolio.realized_pnl = realized_pnl
        portfolio.total_pnl = unrealized_pnl + realized_pnl
        portfolio.total_pnl_pct = (
            float(portfolio.total_pnl / portfolio.initial_capital * 100)
            if portfolio.initial_capital > 0 else 0
        )

        # Daily P&L (compare with previous day)
        # This would need historical snapshots - simplified for now
        portfolio.daily_pnl = Decimal("0")
        portfolio.daily_pnl_pct = 0.0

        portfolio.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(portfolio)
        return portfolio

    async def get_portfolio_summary(self, portfolio_id: int) -> dict:
        """Get portfolio summary with key metrics."""
        portfolio = await self.get_portfolio(portfolio_id)
        if not portfolio:
            return {}

        # Sector allocation
        stmt = select(
            Position.sector,
            func.sum(Position.market_value).label("total_value"),
            func.count(Position.id).label("count"),
        ).where(
            and_(Position.portfolio_id == portfolio_id, Position.quantity > 0)
        ).group_by(Position.sector)
        result = await self.session.execute(stmt)
        sectors = [
            {"sector": row.sector or "Unknown", "value": float(row.total_value), "count": row.count}
            for row in result.all()
        ]

        # Top positions
        stmt = select(Position).where(
            and_(Position.portfolio_id == portfolio_id, Position.quantity > 0)
        ).order_by(Position.market_value.desc()).limit(10)
        result = await self.session.execute(stmt)
        top_positions = list(result.scalars().all())

        return {
            "portfolio_id": portfolio.id,
            "portfolio_code": portfolio.portfolio_id,
            "name": portfolio.name,
            "total_value": float(portfolio.total_value),
            "cash_balance": float(portfolio.cash_balance),
            "invested_value": float(portfolio.invested_value),
            "total_pnl": float(portfolio.total_pnl),
            "total_pnl_pct": portfolio.total_pnl_pct,
            "daily_pnl": float(portfolio.daily_pnl),
            "daily_pnl_pct": portfolio.daily_pnl_pct,
            "unrealized_pnl": float(portfolio.unrealized_pnl),
            "realized_pnl": float(portfolio.realized_pnl),
            "var_95": float(portfolio.var_95) if portfolio.var_95 else None,
            "max_drawdown": portfolio.max_drawdown,
            "current_drawdown": portfolio.current_drawdown,
            "sharpe_ratio": portfolio.sharpe_ratio,
            "positions_count": len([p for p in top_positions if p.quantity > 0]),
            "sector_allocation": sectors,
            "top_positions": [
                {
                    "symbol": p.symbol,
                    "quantity": p.quantity,
                    "market_value": float(p.market_value),
                    "unrealized_pnl_pct": p.unrealized_pnl_pct,
                    "sector": p.sector,
                }
                for p in top_positions
            ],
            "updated_at": portfolio.updated_at,
        }

    # Position Management
    async def create_position(self, data: PositionCreate) -> Position:
        """Create a new position."""
        position = Position(
            portfolio_id=data.portfolio_id,
            symbol=data.symbol.upper(),
            name=data.name,
            exchange=data.exchange,
            isin=data.isin,
            sector=data.sector,
            industry=data.industry,
            side=data.side,
            quantity=data.quantity,
            avg_entry_price=data.avg_entry_price,
            current_price=data.avg_entry_price,
            market_value=Decimal(str(data.quantity)) * Decimal(str(data.avg_entry_price)),
            total_cost=Decimal(str(data.quantity)) * Decimal(str(data.avg_entry_price)),
            tags=data.tags,
            notes=data.notes,
        )
        self.session.add(position)
        await self.session.commit()
        await self.session.refresh(position)
        return position

    async def get_position(self, position_id: int) -> Position | None:
        """Get position by ID."""
        stmt = select(Position).where(Position.id == position_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_position_by_symbol(self, portfolio_id: int, symbol: str) -> Position | None:
        """Get position by portfolio and symbol."""
        stmt = select(Position).where(
            and_(Position.portfolio_id == portfolio_id, Position.symbol == symbol.upper())
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_positions(
        self,
        portfolio_id: int,
        side: PositionSide | None = None,
        sector: str | None = None,
    ) -> list[Position]:
        """List positions for a portfolio."""
        stmt = select(Position).where(Position.portfolio_id == portfolio_id)
        if side:
            stmt = stmt.where(Position.side == side)
        if sector:
            stmt = stmt.where(Position.sector == sector)
        stmt = stmt.order_by(Position.market_value.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_position(self, position_id: int, data: PositionUpdate, current_price: float | None = None) -> Position | None:
        """Update position."""
        position = await self.get_position(position_id)
        if not position:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(position, field, value)

        # Recalculate if price or quantity changed
        if current_price is not None:
            position.current_price = current_price
        if "quantity" in update_data or "avg_entry_price" in update_data or current_price is not None:
            position.market_value = Decimal(str(position.quantity)) * Decimal(str(position.current_price))
            position.unrealized_pnl = position.market_value - Decimal(str(position.total_cost))
            if position.total_cost > 0:
                position.unrealized_pnl_pct = float(position.unrealized_pnl / position.total_cost * 100)

        position.last_updated = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(position)
        return position

    async def close_position(self, position_id: int, exit_price: float, exit_date: datetime | None = None) -> Position:
        """Close a position completely."""
        position = await self.get_position(position_id)
        if not position:
            raise ValueError(f"Position {position_id} not found")

        # Calculate realized P&L
        gross_value = Decimal(str(position.quantity)) * Decimal(str(exit_price))
        costs = calculate_total_costs(
            gross_value=float(gross_value),
            side=position.side.value,
            is_intraday=(exit_date.date() == position.entry_date.date() if exit_date else False),
        )

        net_value = gross_value - Decimal(str(costs["total_cost"]))
        realized_pnl = net_value - Decimal(str(position.total_cost))

        position.realized_pnl += realized_pnl
        position.unrealized_pnl = Decimal("0")
        position.unrealized_pnl_pct = 0.0
        position.quantity = 0
        position.market_value = Decimal("0")
        position.current_price = exit_price
        position.last_updated = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(position)
        return position

    async def adjust_position(
        self,
        portfolio_id: int,
        symbol: str,
        quantity_change: int,
        price: float,
        side: PositionSide,
        costs: dict | None = None,
    ) -> Position:
        """Adjust position quantity (add or reduce)."""
        position = await self.get_position_by_symbol(portfolio_id, symbol)

        if position:
            # Update existing position
            if side == position.side:
                # Adding to position
                new_quantity = position.quantity + quantity_change
                new_cost = position.total_cost + Decimal(str(quantity_change)) * Decimal(str(price))
                position.avg_entry_price = float(new_cost / new_quantity) if new_quantity > 0 else 0
                position.quantity = new_quantity
                position.total_cost = new_cost
            else:
                # Reducing/flipping position
                if quantity_change >= position.quantity:
                    # Close and flip
                    realized = (Decimal(str(price)) - Decimal(str(position.avg_entry_price))) * Decimal(str(position.quantity))
                    if position.side == PositionSide.SHORT:
                        realized = -realized
                    position.realized_pnl += realized
                    position.quantity = quantity_change - position.quantity
                    position.side = side
                    position.avg_entry_price = price
                    position.total_cost = Decimal(str(position.quantity)) * Decimal(str(price))
                else:
                    # Partial close
                    realized = (Decimal(str(price)) - Decimal(str(position.avg_entry_price))) * Decimal(str(quantity_change))
                    if position.side == PositionSide.SHORT:
                        realized = -realized
                    position.realized_pnl += realized
                    position.quantity -= quantity_change
                    position.total_cost = Decimal(str(position.quantity)) * Decimal(str(position.avg_entry_price))
        else:
            # Create new position
            position = Position(
                portfolio_id=portfolio_id,
                symbol=symbol.upper(),
                name=symbol,  # Would be looked up in real implementation
                side=side,
                quantity=quantity_change,
                avg_entry_price=price,
                current_price=price,
                market_value=Decimal(str(quantity_change)) * Decimal(str(price)),
                total_cost=Decimal(str(quantity_change)) * Decimal(str(price)),
            )
            self.session.add(position)

        # Apply costs if provided
        if costs:
            position.brokerage_paid += Decimal(str(costs.get("commission", 0)))
            position.taxes_paid += Decimal(str(costs.get("stt", 0) + costs.get("stamp_duty", 0)))

        position.market_value = Decimal(str(position.quantity)) * Decimal(str(position.current_price))
        position.unrealized_pnl = position.market_value - position.total_cost
        if position.total_cost > 0:
            position.unrealized_pnl_pct = float(position.unrealized_pnl / position.total_cost * 100)
        position.last_updated = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(position)
        return position

    # Risk Metrics
    async def calculate_var(self, portfolio_id: int, confidence: float = 0.95, lookback_days: int = 252) -> Decimal:
        """Calculate Value at Risk for portfolio."""
        # Simplified VaR calculation - in production use historical simulation or parametric
        from app.services.market_data import MarketDataService

        market_service = MarketDataService(self.session)
        summary = await self.get_portfolio_summary(portfolio_id)

        if not summary or not summary["top_positions"]:
            return Decimal("0")

        # Get portfolio returns
        portfolio_value = Decimal(str(summary["total_value"]))
        # Simplified: assume 15% annual volatility
        daily_vol = Decimal("0.15") / Decimal(str(252**0.5))
        var = portfolio_value * daily_vol * Decimal(str(1.65 if confidence == 0.95 else 2.33))

        return var.quantize(Decimal("0.01"))

    async def check_risk_limits(self, portfolio_id: int) -> dict[str, Any]:
        """Check portfolio against risk limits."""
        portfolio = await self.get_portfolio(portfolio_id)
        if not portfolio:
            return {"breaches": [], "warnings": []}

        summary = await self.get_portfolio_summary(portfolio_id)
        breaches = []
        warnings = []

        # Position size limit
        for pos in summary["top_positions"]:
            pct = pos["market_value"] / summary["total_value"] * 100 if summary["total_value"] > 0 else 0
            if pct > portfolio.max_position_size_pct:
                breaches.append({
                    "type": "position_size",
                    "symbol": pos["symbol"],
                    "current_pct": pct,
                    "limit_pct": portfolio.max_position_size_pct,
                })
            elif pct > portfolio.max_position_size_pct * 0.8:
                warnings.append({
                    "type": "position_size",
                    "symbol": pos["symbol"],
                    "current_pct": pct,
                    "limit_pct": portfolio.max_position_size_pct,
                })

        # Sector exposure limit
        for sector in summary["sector_allocation"]:
            pct = sector["value"] / summary["total_value"] * 100 if summary["total_value"] > 0 else 0
            if pct > portfolio.max_sector_exposure_pct:
                breaches.append({
                    "type": "sector_exposure",
                    "sector": sector["sector"],
                    "current_pct": pct,
                    "limit_pct": portfolio.max_sector_exposure_pct,
                })
            elif pct > portfolio.max_sector_exposure_pct * 0.8:
                warnings.append({
                    "type": "sector_exposure",
                    "sector": sector["sector"],
                    "current_pct": pct,
                    "limit_pct": portfolio.max_sector_exposure_pct,
                })

        # Drawdown limit
        if portfolio.current_drawdown > portfolio.max_drawdown * 0.8:
            warnings.append({
                "type": "drawdown",
                "current": portfolio.current_drawdown,
                "limit": portfolio.max_drawdown,
            })
        if portfolio.current_drawdown > portfolio.max_drawdown:
            breaches.append({
                "type": "drawdown",
                "current": portfolio.current_drawdown,
                "limit": portfolio.max_drawdown,
            })

        return {"breaches": breaches, "warnings": warnings}