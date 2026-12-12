"""Self-sustaining business model service for the Investment Office.

This service implements revenue generation, cost management, and sustainability
mechanisms to make the investment office self-sustaining.
"""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Optional
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.portfolio import Portfolio, Position
from app.models.trading import Trade, Order
from app.models.agent import Agent, AgentRole
from app.models.audit import AuditLog, AuditEventType
from app.models.governance import Vote, VoteStatus
from app.models.market import Signal
from app.core.config import settings

if TYPE_CHECKING:
    from app.models.portfolio import Portfolio as PortfolioModel

logger = logging.getLogger(__name__)


class BusinessModelService:
    """Service for managing the self-sustaining business model."""

    def __init__(self, session: AsyncSession):
        self.session = session

    # Revenue Streams
    async def calculate_management_fees(
        self,
        portfolio_id: int,
        annual_rate: float = 0.02,  # 2% annually
    ) -> Decimal:
        """Calculate management fees based on AUM."""
        portfolio = await self.session.get(Portfolio, portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        # Monthly fee = AUM * annual_rate / 12
        aum = Decimal(str(portfolio.total_value))
        monthly_fee = aum * Decimal(str(annual_rate)) / Decimal("12")
        return monthly_fee.quantize(Decimal("0.01"))

    async def calculate_performance_fees(
        self,
        portfolio_id: int,
        hurdle_rate: float = 0.08,  # 8% annual hurdle
        performance_fee_rate: float = 0.20,  # 20% of excess returns
    ) -> Decimal:
        """Calculate performance fees (high water mark)."""
        portfolio = await self.session.get(Portfolio, portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        # Check if returns exceed hurdle rate
        annual_return = portfolio.total_pnl_pct
        if annual_return <= hurdle_rate:
            return Decimal("0")

        excess_return = annual_return - hurdle_rate
        fee_base = Decimal(str(portfolio.initial_capital)) * Decimal(str(excess_return))
        performance_fee = fee_base * Decimal(str(performance_fee_rate))
        return performance_fee.quantize(Decimal("0.01"))

    async def calculate_brokerage_revenue(
        self,
        portfolio_id: int,
        period_days: int = 30,
    ) -> Decimal:
        """Calculate brokerage revenue from trade commissions."""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        stmt = select(func.sum(Trade.brokerage)).where(
            and_(
                Trade.portfolio_id == portfolio_id,
                Trade.executed_at >= start_date,
                Trade.executed_at <= end_date,
            )
        )
        result = await self.session.execute(stmt)
        total_brokerage = result.scalar() or 0
        return Decimal(str(total_brokerage))

    async def calculate_data_service_revenue(
        self,
        period_days: int = 30,
    ) -> Decimal:
        """Calculate revenue from data services (if offered externally)."""
        # Placeholder for external data service revenue
        # Could include: API access fees, report subscriptions, signal subscriptions
        return Decimal("0")

    # Cost Management
    async def calculate_operational_costs(
        self,
        period_days: int = 30,
    ) -> dict:
        """Calculate operational costs for the period."""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        # 1. Infrastructure costs (cloud, database, APIs)
        infrastructure_cost = await self._calculate_infrastructure_costs(period_days)

        # 2. Data provider costs
        data_cost = await self._calculate_data_provider_costs(period_days)

        # 3. Agent "salary" costs (performance-based)
        agent_cost = await self._calculate_agent_costs(period_days)

        # 4. Compliance & regulatory costs
        compliance_cost = await self._calculate_compliance_costs(period_days)

        # 5. Trading costs (STT, stamp duty, exchange fees - already in trades)
        trading_cost = await self._calculate_trading_costs(portfolio_id=None, period_days=period_days)

        total = infrastructure_cost + data_cost + agent_cost + compliance_cost + trading_cost

        return {
            "period_days": period_days,
            "infrastructure": infrastructure_cost,
            "data_providers": data_cost,
            "agent_compensation": agent_cost,
            "compliance": compliance_cost,
            "trading_costs": trading_cost,
            "total": total,
        }

    async def _calculate_infrastructure_costs(self, period_days: int) -> Decimal:
        """Calculate cloud/infrastructure costs."""
        # Estimated monthly costs for a small deployment
        monthly_estimate = Decimal("5000")  # INR 5000/month for small cloud setup
        daily = monthly_estimate / Decimal("30")
        return (daily * Decimal(str(period_days))).quantize(Decimal("0.01"))

    async def _calculate_data_provider_costs(self, period_days: int) -> Decimal:
        """Calculate data provider subscription costs."""
        # Most providers have free tiers; paid tiers for higher limits
        # Alpha Vantage Premium: ~$50/month, Twelve Data: ~$50/month
        # Using free tiers mostly, so minimal cost
        monthly_estimate = Decimal("2000")  # INR 2000/month for premium data
        daily = monthly_estimate / Decimal("30")
        return (daily * Decimal(str(period_days))).quantize(Decimal("0.01"))

    async def _calculate_agent_costs(self, period_days: int) -> Decimal:
        """Calculate agent compensation (performance-based)."""
        # Agents get "paid" based on performance
        # This is simulated - in reality this would be the firm's profit sharing
        stmt = select(Agent).where(Agent.is_active == True)
        result = await self.session.execute(stmt)
        agents = result.scalars().all()

        total_cost = Decimal("0")
        for agent in agents:
            # Base "salary" + performance bonus
            base = Decimal("10000")  # INR 10k/month base
            performance_bonus = Decimal(str(agent.performance_score)) * Decimal("100")  # INR 100 per performance point
            monthly_cost = base + performance_bonus
            daily_cost = monthly_cost / Decimal("30")
            total_cost += daily_cost * Decimal(str(period_days))

        return total_cost.quantize(Decimal("0.01"))

    async def _calculate_compliance_costs(self, period_days: int) -> Decimal:
        """Calculate compliance and regulatory costs."""
        # SEBI registration, audit fees, legal, reporting
        monthly_estimate = Decimal("15000")  # INR 15k/month
        daily = monthly_estimate / Decimal("30")
        return (daily * Decimal(str(period_days))).quantize(Decimal("0.01"))

    async def _calculate_trading_costs(
        self,
        portfolio_id: Optional[int],
        period_days: int,
    ) -> Decimal:
        """Calculate total trading costs (STT, stamp duty, GST, etc.)."""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        stmt = select(
            func.sum(Trade.stt),
            func.sum(Trade.stamp_duty),
            func.sum(Trade.exchange_fees),
            func.sum(Trade.sebi_fees),
            func.sum(Trade.gst),
            func.sum(Trade.brokerage),
            func.sum(Trade.dp_charges),
        ).where(
            and_(
                Trade.executed_at >= start_date,
                Trade.executed_at <= end_date,
            )
        )
        if portfolio_id:
            stmt = stmt.where(Trade.portfolio_id == portfolio_id)

        result = await self.session.execute(stmt)
        row = result.one()
        total = sum(Decimal(str(v or 0)) for v in row)
        return total.quantize(Decimal("0.01"))

    # Profitability Analysis
    async def calculate_profitability(
        self,
        portfolio_id: int,
        period_days: int = 30,
    ) -> dict:
        """Calculate overall profitability of the investment office."""
        # Revenue
        mgmt_fees = await self.calculate_management_fees(portfolio_id)
        perf_fees = await self.calculate_performance_fees(portfolio_id)
        brokerage_rev = await self.calculate_brokerage_revenue(portfolio_id, period_days)
        data_rev = await self.calculate_data_service_revenue(period_days)

        total_revenue = mgmt_fees + perf_fees + brokerage_rev + data_rev

        # Costs
        costs = await self.calculate_operational_costs(period_days)
        total_costs = costs["total"]

        # Net profit
        net_profit = total_revenue - total_costs
        profit_margin = (net_profit / total_revenue * 100) if total_revenue > 0 else Decimal("0")

        return {
            "period_days": period_days,
            "revenue": {
                "management_fees": mgmt_fees,
                "performance_fees": perf_fees,
                "brokerage_revenue": brokerage_rev,
                "data_services": data_rev,
                "total": total_revenue,
            },
            "costs": costs,
            "net_profit": net_profit,
            "profit_margin_pct": profit_margin.quantize(Decimal("0.01")),
            "is_profitable": net_profit > 0,
        }

    # Sustainability Metrics
    async def calculate_runway(
        self,
        portfolio_id: int,
    ) -> dict:
        """Calculate financial runway in months."""
        portfolio = await self.session.get(Portfolio, portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        # Monthly burn rate
        costs = await self.calculate_operational_costs(30)
        monthly_burn = costs["total"]

        # Available capital (cash + liquid positions)
        available_capital = Decimal(str(portfolio.cash_balance))

        if monthly_burn <= 0:
            return {"runway_months": float('inf'), "monthly_burn": monthly_burn, "available_capital": available_capital}

        runway = available_capital / monthly_burn

        return {
            "runway_months": float(runway.quantize(Decimal("0.1"))),
            "monthly_burn": monthly_burn,
            "available_capital": available_capital,
            "status": "healthy" if runway > 12 else "warning" if runway > 6 else "critical",
        }

    async def calculate_breakeven_aum(
        self,
        annual_management_fee: float = 0.02,
    ) -> Decimal:
        """Calculate AUM needed to break even."""
        monthly_costs = await self.calculate_operational_costs(30)
        annual_costs = monthly_costs["total"] * Decimal("12")

        # AUM * fee_rate = annual_costs
        # AUM = annual_costs / fee_rate
        breakeven_aum = annual_costs / Decimal(str(annual_management_fee))
        return breakeven_aum.quantize(Decimal("0.01"))

    # Reporting
    async def generate_business_report(
        self,
        portfolio_id: int,
        period_days: int = 30,
    ) -> dict:
        """Generate comprehensive business model report."""
        profitability = await self.calculate_profitability(portfolio_id, period_days)
        runway = await self.calculate_runway(portfolio_id)
        breakeven = await self.calculate_breakeven_aum()

        portfolio = await self.session.get(Portfolio, portfolio_id)

        return {
            "report_date": datetime.utcnow().isoformat(),
            "period_days": period_days,
            "portfolio": {
                "id": portfolio.portfolio_id,
                "name": portfolio.name,
                "aum": portfolio.total_value,
            },
            "profitability": profitability,
            "runway": runway,
            "breakeven_aum": breakeven,
            "recommendations": self._generate_recommendations(profitability, runway),
        }

    def _generate_recommendations(self, profitability: dict, runway: dict) -> list[str]:
        """Generate actionable recommendations."""
        recs = []

        if not profitability["is_profitable"]:
            recs.append("❌ Operating at a loss - increase AUM or reduce costs")
            recs.append(f"   Need ₹{profitability['costs']['total'] - profitability['revenue']['total']:.0f} more monthly revenue")

        if profitability["profit_margin_pct"] < 20:
            recs.append("⚠️ Low profit margin - optimize cost structure")

        if runway["runway_months"] < 12:
            recs.append(f"⚠️ Runway only {runway['runway_months']:.1f} months - secure funding or reduce burn")

        if runway["runway_months"] < 6:
            recs.append("🚨 CRITICAL: Runway under 6 months - immediate action required")

        # Cost optimization suggestions
        costs = profitability["costs"]
        if costs["agent_compensation"] > costs["total"] * Decimal("0.4"):
            recs.append("💡 Agent compensation >40% of costs - review performance-based structure")

        if costs["infrastructure"] > costs["total"] * Decimal("0.2"):
            recs.append("💡 Infrastructure >20% of costs - optimize cloud spending")

        if not recs:
            recs.append("✅ Business model is healthy and sustainable")

        return recs

    # Agent Incentive Alignment
    async def calculate_agent_pnl_attribution(
        self,
        agent_id: int,
        period_days: int = 30,
    ) -> dict:
        """Calculate P&L attribution to specific agent decisions."""
        agent = await self.session.get(Agent, agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        # Get votes cast by agent that led to executed trades
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=period_days)

        from app.models.governance import Vote, VoteStatus
        from app.models.market import Signal

        stmt = select(Vote).where(
            and_(
                Vote.agent_id == agent_id,
                Vote.status == VoteStatus.CAST,
                Vote.created_at >= start_date,
            )
        ).options(selectinload(Vote.signal))

        result = await self.session.execute(stmt)
        votes = result.scalars().all()

        attributed_pnl = Decimal("0")
        attributed_trades = 0

        for vote in votes:
            if vote.signal and vote.signal.executed_trade_id:
                trade = await self.session.get(Trade, vote.signal.executed_trade_id)
                if trade:
                    # Weight by voting weight
                    weight = Decimal(str(vote.weight))
                    attributed_pnl += Decimal(str(trade.realized_pnl)) * weight
                    attributed_trades += 1

        return {
            "agent_id": agent.agent_id,
            "name": agent.name,
            "role": agent.role.value,
            "period_days": period_days,
            "votes_cast": len(votes),
            "attributed_trades": attributed_trades,
            "attributed_pnl": attributed_pnl.quantize(Decimal("0.01")),
            "pnl_per_vote": (attributed_pnl / len(votes)).quantize(Decimal("0.01")) if votes else Decimal("0"),
        }

    async def distribute_profit_sharing(
        self,
        portfolio_id: int,
        profit_pool_pct: float = 0.10,  # 10% of profits to agent pool
    ) -> dict:
        """Calculate profit sharing distribution among agents."""
        portfolio = await self.session.get(Portfolio, portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        # Calculate net profit
        profitability = await self.calculate_profitability(portfolio_id, 30)
        net_profit = profitability["net_profit"]

        if net_profit <= 0:
            return {"distributed": False, "reason": "No profit to distribute"}

        pool = net_profit * Decimal(str(profit_pool_pct))

        # Distribute based on performance scores
        stmt = select(Agent).where(Agent.is_active == True)
        result = await self.session.execute(stmt)
        agents = result.scalars().all()

        total_score = sum(Decimal(str(a.performance_score)) for a in agents)
        if total_score == 0:
            return {"distributed": False, "reason": "No performance data"}

        distributions = []
        for agent in agents:
            share = pool * Decimal(str(agent.performance_score)) / total_score
            distributions.append({
                "agent_id": agent.agent_id,
                "name": agent.name,
                "role": agent.role.value,
                "performance_score": agent.performance_score,
                "share": share.quantize(Decimal("0.01")),
            })

        return {
            "distributed": True,
            "total_pool": pool.quantize(Decimal("0.01")),
            "distributions": distributions,
        }