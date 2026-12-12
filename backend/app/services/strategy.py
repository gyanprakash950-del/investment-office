"""Strategy service for trading strategy management."""

import logging
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.strategy import Strategy, StrategyType, StrategyStatus
from app.models.agent import Agent
from app.models.portfolio import Portfolio
from app.schemas.strategy import StrategyCreate, StrategyUpdate

if TYPE_CHECKING:
    from app.services.portfolio import PortfolioService
    from app.services.trading import TradingService

logger = logging.getLogger(__name__)


class StrategyService:
    """Service for strategy management."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_strategy(self, data: StrategyCreate, creator_id: int) -> Strategy:
        """Create a new strategy."""
        # Validate creator
        creator = await self.session.get(Agent, creator_id)
        if not creator:
            raise ValueError(f"Agent {creator_id} not found")

        # Validate owner if provided
        if data.owner_id:
            owner = await self.session.get(Agent, data.owner_id)
            if not owner:
                raise ValueError(f"Owner agent {data.owner_id} not found")

        # Validate portfolio if provided
        if data.portfolio_id:
            portfolio = await self.session.get(Portfolio, data.portfolio_id)
            if not portfolio:
                raise ValueError(f"Portfolio {data.portfolio_id} not found")

        strategy = Strategy(
            strategy_id=data.strategy_id,
            name=data.name,
            description=data.description,
            strategy_type=data.strategy_type,
            sub_type=data.sub_type,
            creator_id=creator_id,
            owner_id=data.owner_id,
            portfolio_id=data.portfolio_id,
            parameters=data.parameters,
            universe=data.universe,
            benchmarks=data.benchmarks,
            max_position_size_pct=data.max_position_size_pct,
            max_sector_exposure_pct=data.max_sector_exposure_pct,
            max_drawdown_pct=data.max_drawdown_pct,
            stop_loss_pct=data.stop_loss_pct,
            take_profit_pct=data.take_profit_pct,
            max_leverage=data.max_leverage,
            var_limit_95=data.var_limit_95,
            default_order_type=data.default_order_type,
            default_algorithm=data.default_algorithm,
            rebalance_frequency=data.rebalance_frequency,
            min_trade_size=data.min_trade_size,
            tags=data.tags,
            version=data.version,
            status=StrategyStatus.DRAFT,
        )
        self.session.add(strategy)
        await self.session.commit()
        await self.session.refresh(strategy)
        return strategy

    async def get_strategy(self, strategy_id: int) -> Strategy | None:
        """Get strategy by ID."""
        stmt = select(Strategy).where(Strategy.id == strategy_id).options(
            selectinload(Strategy.creator),
            selectinload(Strategy.owner),
            selectinload(Strategy.portfolio),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_strategy_by_code(self, strategy_code: str) -> Strategy | None:
        """Get strategy by strategy_id code."""
        stmt = select(Strategy).where(Strategy.strategy_id == strategy_code).options(
            selectinload(Strategy.creator),
            selectinload(Strategy.owner),
            selectinload(Strategy.portfolio),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_strategies(
        self,
        skip: int = 0,
        limit: int = 100,
        strategy_type: StrategyType | None = None,
        status: StrategyStatus | None = None,
        creator_id: int | None = None,
        owner_id: int | None = None,
        portfolio_id: int | None = None,
        is_active: bool | None = None,
    ) -> list[Strategy]:
        """List strategies with filters."""
        stmt = select(Strategy).options(
            selectinload(Strategy.creator),
            selectinload(Strategy.owner),
            selectinload(Strategy.portfolio),
        )
        if strategy_type:
            stmt = stmt.where(Strategy.strategy_type == strategy_type)
        if status:
            stmt = stmt.where(Strategy.status == status)
        if creator_id:
            stmt = stmt.where(Strategy.creator_id == creator_id)
        if owner_id:
            stmt = stmt.where(Strategy.owner_id == owner_id)
        if portfolio_id:
            stmt = stmt.where(Strategy.portfolio_id == portfolio_id)
        if is_active is not None:
            stmt = stmt.where(Strategy.is_active == is_active)
        stmt = stmt.offset(skip).limit(limit).order_by(Strategy.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_strategy(self, strategy_id: int, data: StrategyUpdate) -> Strategy | None:
        """Update strategy."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(strategy, field, value)

        # Handle status transitions
        if "status" in update_data:
            new_status = update_data["status"]
            if new_status == StrategyStatus.LIVE and strategy.status != StrategyStatus.LIVE:
                strategy.deployed_at = datetime.utcnow()
                strategy.is_active = True
            elif new_status == StrategyStatus.PAUSED and strategy.status == StrategyStatus.LIVE:
                strategy.paused_at = datetime.utcnow()
                strategy.is_active = False
            elif new_status == StrategyStatus.STOPPED:
                strategy.stopped_at = datetime.utcnow()
                strategy.is_active = False
            elif new_status == StrategyStatus.ARCHIVED:
                strategy.is_active = False

        strategy.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(strategy)
        return strategy

    async def delete_strategy(self, strategy_id: int) -> bool:
        """Delete strategy (only if not live)."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return False

        if strategy.status == StrategyStatus.LIVE:
            raise ValueError("Cannot delete live strategy. Stop it first.")

        await self.session.delete(strategy)
        await self.session.commit()
        return True

    async def deploy_strategy(self, strategy_id: int, allocated_capital: float) -> Strategy | None:
        """Deploy strategy with allocated capital."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return None

        if strategy.status not in [StrategyStatus.DRAFT, StrategyStatus.PAPER_TRADING, StrategyStatus.PAUSED]:
            raise ValueError(f"Cannot deploy strategy in status {strategy.status}")

        strategy.status = StrategyStatus.LIVE
        strategy.is_active = True
        strategy.allocated_capital = allocated_capital
        strategy.available_capital = allocated_capital
        strategy.deployed_at = datetime.utcnow()
        strategy.updated_at = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(strategy)
        return strategy

    async def pause_strategy(self, strategy_id: int) -> Strategy | None:
        """Pause a live strategy."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return None

        if strategy.status != StrategyStatus.LIVE:
            raise ValueError(f"Can only pause live strategy, current: {strategy.status}")

        strategy.status = StrategyStatus.PAUSED
        strategy.is_active = False
        strategy.paused_at = datetime.utcnow()
        strategy.updated_at = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(strategy)
        return strategy

    async def stop_strategy(self, strategy_id: int) -> Strategy | None:
        """Stop a strategy."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return None

        if strategy.status not in [StrategyStatus.LIVE, StrategyStatus.PAUSED, StrategyStatus.PAPER_TRADING]:
            raise ValueError(f"Cannot stop strategy in status {strategy.status}")

        strategy.status = StrategyStatus.STOPPED
        strategy.is_active = False
        strategy.stopped_at = datetime.utcnow()
        strategy.updated_at = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(strategy)
        return strategy

    async def update_performance(
        self,
        strategy_id: int,
        pnl: float,
        trade_result: dict,
    ) -> Strategy | None:
        """Update strategy performance after trade."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return None

        strategy.total_pnl += pnl
        strategy.total_trades += 1

        if pnl > 0:
            strategy.winning_trades += 1
            strategy.avg_win = (
                (strategy.avg_win * (strategy.winning_trades - 1) + pnl) / strategy.winning_trades
            )
        else:
            strategy.losing_trades += 1
            strategy.avg_loss = (
                (strategy.avg_loss * (strategy.losing_trades - 1) + abs(pnl)) / strategy.losing_trades
            )

        if strategy.total_trades > 0:
            strategy.win_rate = strategy.winning_trades / strategy.total_trades

        if strategy.losing_trades > 0:
            strategy.profit_factor = strategy.avg_win * strategy.winning_trades / (strategy.avg_loss * strategy.losing_trades)

        # Update drawdown
        if strategy.total_pnl < 0:
            drawdown = abs(strategy.total_pnl) / strategy.allocated_capital * 100 if strategy.allocated_capital > 0 else 0
            strategy.current_drawdown = drawdown
            strategy.max_drawdown = max(strategy.max_drawdown, drawdown)

        strategy.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(strategy)
        return strategy

    async def check_risk_limits(self, strategy_id: int) -> dict[str, Any]:
        """Check strategy against risk limits."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return {"breaches": [], "warnings": []}

        breaches = []
        warnings = []

        # Drawdown check
        if strategy.current_drawdown > strategy.max_drawdown_pct:
            breaches.append({
                "type": "drawdown",
                "current": strategy.current_drawdown,
                "limit": strategy.max_drawdown_pct,
            })
        elif strategy.current_drawdown > strategy.max_drawdown_pct * 0.8:
            warnings.append({
                "type": "drawdown",
                "current": strategy.current_drawdown,
                "limit": strategy.max_drawdown_pct,
            })

        # Capital deployment
        if strategy.allocated_capital > 0:
            deployed_pct = strategy.deployed_capital / strategy.allocated_capital * 100
            if deployed_pct > 95:
                warnings.append({
                    "type": "capital_deployment",
                    "current_pct": deployed_pct,
                    "message": "Nearly all capital deployed",
                })

        return {"breaches": breaches, "warnings": warnings}

    async def get_strategy_summary(self, strategy_id: int) -> dict:
        """Get strategy summary with key metrics."""
        strategy = await self.get_strategy(strategy_id)
        if not strategy:
            return {}

        return {
            "strategy_id": strategy.id,
            "strategy_code": strategy.strategy_id,
            "name": strategy.name,
            "type": strategy.strategy_type.value,
            "status": strategy.status.value,
            "is_active": strategy.is_active,
            "total_pnl": float(strategy.total_pnl),
            "total_return_pct": strategy.total_return_pct,
            "sharpe_ratio": strategy.sharpe_ratio,
            "max_drawdown": strategy.max_drawdown,
            "current_drawdown": strategy.current_drawdown,
            "win_rate": strategy.win_rate,
            "profit_factor": strategy.profit_factor,
            "total_trades": strategy.total_trades,
            "winning_trades": strategy.winning_trades,
            "losing_trades": strategy.losing_trades,
            "allocated_capital": float(strategy.allocated_capital),
            "deployed_capital": float(strategy.deployed_capital),
            "available_capital": float(strategy.available_capital),
            "creator": strategy.creator.name if strategy.creator else None,
            "owner": strategy.owner.name if strategy.owner else None,
            "portfolio": strategy.portfolio.name if strategy.portfolio else None,
            "created_at": strategy.created_at,
            "deployed_at": strategy.deployed_at,
        }