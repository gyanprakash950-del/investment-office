"""Performance analytics service for portfolios and agents."""

import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Optional
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.portfolio import Portfolio, Position
from app.models.trading import Trade, Order, OrderStatus, OrderSide
from app.models.agent import Agent
from app.models.governance import PerformanceReview
from app.schemas.portfolio import PortfolioPerformance

if TYPE_CHECKING:
    from app.models.portfolio import Portfolio as PortfolioModel

logger = logging.getLogger(__name__)


class PerformanceService:
    """Service for calculating portfolio and agent performance metrics."""

    def __init__(self, session: AsyncSession):
        self.session = session

    # Portfolio Performance
    async def calculate_portfolio_performance(
        self,
        portfolio_id: int,
        period_days: int = 30,
    ) -> PortfolioPerformance:
        """Calculate comprehensive portfolio performance metrics."""
        portfolio = await self.session.get(Portfolio, portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        # Get trades in period
        trades_stmt = select(Trade).where(
            and_(
                Trade.portfolio_id == portfolio_id,
                Trade.executed_at >= start_date,
                Trade.executed_at <= end_date,
            )
        )
        trades_result = await self.session.execute(trades_stmt)
        trades = trades_result.scalars().all()

        # Calculate metrics
        total_trades = len(trades)
        winning_trades = len([t for t in trades if t.realized_pnl > 0])
        losing_trades = len([t for t in trades if t.realized_pnl < 0])
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

        gross_profit = sum(t.realized_pnl for t in trades if t.realized_pnl > 0)
        gross_loss = abs(sum(t.realized_pnl for t in trades if t.realized_pnl < 0))
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else float('inf')

        # Daily returns for Sharpe/Sortino
        daily_returns = await self._calculate_daily_returns(portfolio_id, start_date, end_date)

        sharpe_ratio = self._calculate_sharpe(daily_returns)
        sortino_ratio = self._calculate_sortino(daily_returns)

        # Max drawdown
        max_dd, current_dd = await self._calculate_drawdowns(portfolio_id, start_date, end_date)

        return PortfolioPerformance(
            portfolio_id=portfolio.portfolio_id,
            period_days=period_days,
            start_date=start_date,
            end_date=end_date,
            total_return_pct=portfolio.total_pnl_pct,
            daily_return_pct=portfolio.daily_pnl_pct,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            gross_profit=gross_profit,
            gross_loss=gross_loss,
            profit_factor=profit_factor,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            max_drawdown=max_dd,
            current_drawdown=current_dd,
            var_95=portfolio.var_95,
            var_99=portfolio.var_99,
        )

    async def _calculate_daily_returns(
        self,
        portfolio_id: int,
        start_date: datetime,
        end_date: datetime,
    ) -> list[float]:
        """Calculate daily returns for a portfolio."""
        # This would typically query a daily portfolio valuation table
        # For now, return empty list - would need daily snapshots table
        return []

    def _calculate_sharpe(self, returns: list[float], risk_free_rate: float = 0.06) -> Optional[float]:
        """Calculate Sharpe ratio from daily returns."""
        if len(returns) < 2:
            return None
        import statistics
        mean_return = statistics.mean(returns)
        std_return = statistics.stdev(returns) if len(returns) > 1 else 0
        if std_return == 0:
            return None
        # Annualize (assuming 252 trading days)
        return ((mean_return - risk_free_rate / 252) / std_return) * (252 ** 0.5)

    def _calculate_sortino(self, returns: list[float], risk_free_rate: float = 0.06) -> Optional[float]:
        """Calculate Sortino ratio from daily returns."""
        if len(returns) < 2:
            return None
        import statistics
        mean_return = statistics.mean(returns)
        downside_returns = [r for r in returns if r < 0]
        if not downside_returns:
            return float('inf')
        downside_std = statistics.stdev(downside_returns) if len(downside_returns) > 1 else 0
        if downside_std == 0:
            return None
        return ((mean_return - risk_free_rate / 252) / downside_std) * (252 ** 0.5)

    async def _calculate_drawdowns(
        self,
        portfolio_id: int,
        start_date: datetime,
        end_date: datetime,
    ) -> tuple[float, float]:
        """Calculate max and current drawdown."""
        # This would need daily portfolio values
        # Return placeholder values
        portfolio = await self.session.get(Portfolio, portfolio_id)
        return portfolio.max_drawdown, portfolio.current_drawdown

    # Agent Performance
    async def calculate_agent_performance(
        self,
        agent_id: int,
        period_days: int = 30,
    ) -> dict:
        """Calculate agent performance metrics."""
        agent = await self.session.get(Agent, agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        # Get votes in period
        from app.models.governance import Vote, VoteStatus
        votes_stmt = select(Vote).where(
            and_(
                Vote.agent_id == agent_id,
                Vote.created_at >= start_date,
                Vote.status == VoteStatus.CAST,
            )
        )
        votes_result = await self.session.execute(votes_stmt)
        votes = votes_result.scalars().all()

        # Get deliberations
        from app.models.governance import Deliberation
        delib_stmt = select(Deliberation).where(
            and_(
                Deliberation.agent_id == agent_id,
                Deliberation.created_at >= start_date,
            )
        )
        delib_result = await self.session.execute(delib_stmt)
        deliberations = delib_result.scalars().all()

        # Calculate metrics
        total_votes = len(votes)
        vetoes_used = len([v for v in votes if v.is_veto])
        deliberations_initiated = len(deliberations)

        # Accuracy based on vote outcomes (would need signal outcome tracking)
        accuracy = agent.performance_score

        return {
            "agent_id": agent.agent_id,
            "name": agent.name,
            "role": agent.role.value,
            "period_days": period_days,
            "total_votes": total_votes,
            "vetoes_used": vetoes_used,
            "deliberations_initiated": deliberations_initiated,
            "accuracy_pct": accuracy,
            "consecutive_losses": agent.consecutive_losses,
            "performance_grade": self._get_grade(accuracy),
        }

    def _get_grade(self, score: float) -> str:
        """Convert score to letter grade."""
        if score >= 95: return "A+"
        if score >= 90: return "A"
        if score >= 85: return "B+"
        if score >= 80: return "B"
        if score >= 75: return "C+"
        if score >= 70: return "C"
        if score >= 60: return "D"
        return "F"

    # Attribution Analysis
    async def calculate_attribution(
        self,
        portfolio_id: int,
        period_days: int = 30,
    ) -> dict:
        """Calculate performance attribution by sector, strategy, etc."""
        portfolio = await self.session.get(Portfolio, portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        # Get positions with sector info
        positions_stmt = select(Position).where(
            and_(
                Position.portfolio_id == portfolio_id,
                Position.quantity > 0,
            )
        )
        positions_result = await self.session.execute(positions_stmt)
        positions = positions_result.scalars().all()

        # Group by sector
        sector_allocation = {}
        sector_pnl = {}
        for pos in positions:
            sector = pos.sector or "Unknown"
            sector_allocation[sector] = sector_allocation.get(sector, 0) + pos.market_value
            sector_pnl[sector] = sector_pnl.get(sector, 0) + pos.unrealized_pnl

        total_value = sum(sector_allocation.values())
        sector_weights = {s: v / total_value * 100 for s, v in sector_allocation.items()} if total_value > 0 else {}

        return {
            "portfolio_id": portfolio.portfolio_id,
            "period_days": period_days,
            "sector_allocation": sector_weights,
            "sector_pnl": sector_pnl,
            "total_positions": len(positions),
        }

    # Risk Metrics
    async def calculate_var(
        self,
        portfolio_id: int,
        confidence: float = 0.95,
        period_days: int = 252,
    ) -> float:
        """Calculate Value at Risk using historical simulation."""
        # This would need historical portfolio returns
        # Placeholder implementation
        portfolio = await self.session.get(Portfolio, portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")
        return portfolio.var_95 or 0.0

    async def calculate_beta(
        self,
        portfolio_id: int,
        benchmark: str = "NIFTY50",
        period_days: int = 252,
    ) -> Optional[float]:
        """Calculate portfolio beta vs benchmark."""
        # Would need benchmark returns and portfolio returns
        portfolio = await self.session.get(Portfolio, portfolio_id)
        return portfolio.beta

    # Reporting
    async def generate_performance_report(
        self,
        portfolio_id: int,
        period_days: int = 30,
    ) -> dict:
        """Generate comprehensive performance report."""
        perf = await self.calculate_portfolio_performance(portfolio_id, period_days)
        attribution = await self.calculate_attribution(portfolio_id, period_days)

        portfolio = await self.session.get(Portfolio, portfolio_id)

        return {
            "portfolio": {
                "id": portfolio.portfolio_id,
                "name": portfolio.name,
                "total_value": portfolio.total_value,
                "cash_balance": portfolio.cash_balance,
                "invested_value": portfolio.invested_value,
            },
            "performance": perf.model_dump() if hasattr(perf, 'model_dump') else perf.__dict__,
            "attribution": attribution,
            "generated_at": datetime.utcnow().isoformat(),
        }