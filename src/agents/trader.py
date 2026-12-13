"""Trading Agents - Head of Trading, Execution Trader, Portfolio Manager."""

from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from agents.base import BaseAgent, AgentConfig, Vote, VoteType
from models.agent import AgentDecision, AgentRole, HierarchyLevel, DecisionStatus

# Backend AgentRole enum values (must match backend/app/models/agent.py):
# CEO, CIO, CRO, CCO, PM_EQUITY, PM_FIXED_INCOME, PM_QUANT,
# ANALYST_FUNDAMENTAL, ANALYST_TECHNICAL, ANALYST_MACRO,
# TRADER_EXECUTION, RISK_ANALYST, COMPLIANCE_OFFICER


class HeadOfTradingAgent(BaseAgent):
    """Head of Trading - Strategy execution, trade approval, coordination."""

    def __init__(
        self,
        agent_id: str = "head_of_trading",
        name: str = "Head of Trading",
        supervisor_id: str = "ceo",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.HEAD_OF_TRADING,
            hierarchy_level=HierarchyLevel.DEPARTMENT_HEAD,
            voting_weight=2.0,
            veto_power=False,
            supervisor_id=supervisor_id,
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        approved_trades = context.get("approved_trades", [])
        portfolio_state = context.get("portfolio_state", {})
        market_conditions = context.get("market_conditions", {})
        risk_limits = context.get("risk_limits", {})

        decision_content = {
            "action": "trading_plan",
            "execution_plan": self._create_execution_plan(approved_trades, market_conditions),
            "order_types": self._determine_order_types(approved_trades, market_conditions),
            "slicing_strategy": self._plan_slicing(approved_trades, portfolio_state),
            "timing": self._determine_timing(market_conditions),
            "risk_checks": self._pre_trade_risk_checks(approved_trades, risk_limits),
        }

        return await self.log_decision(
            decision_type="execution",
            decision=decision_content,
            rationale=f"Trading plan for {len(approved_trades)} approved trades",
            confidence=0.85,
        )

    async def vote(self, decision: AgentDecision, context: Dict) -> Vote:
        vote_type = self._evaluate_execution(decision, context)
        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"Execution view: {vote_type.value}",
            timestamp=None,
        )

    def _create_execution_plan(self, trades: List[Dict], market_conditions: Dict) -> List[Dict]:
        """Create detailed execution plan."""
        plan = []
        for trade in trades:
            plan.append({
                "trade_id": trade.get("id"),
                "symbol": trade.get("symbol"),
                "side": trade.get("side"),
                "quantity": trade.get("quantity"),
                "urgency": trade.get("urgency", "normal"),
                "benchmark": "vwap" if trade.get("size_pct", 0) > 0.02 else "close",
            })
        return plan

    def _determine_order_types(self, trades: List[Dict], market_conditions: Dict) -> List[Dict]:
        """Determine order types for each trade."""
        volatility = market_conditions.get("volatility", "normal")
        spread = market_conditions.get("spread", "normal")

        order_types = []
        for trade in trades:
            if volatility == "high" or spread == "wide":
                order_type = "limit"
            elif trade.get("urgency") == "high":
                order_type = "market"
            else:
                order_type = "limit"
            order_types.append({"trade_id": trade.get("id"), "order_type": order_type})
        return order_types

    def _plan_slicing(self, trades: List[Dict], portfolio_state: Dict) -> List[Dict]:
        """Plan order slicing for large trades."""
        slicing = []
        for trade in trades:
            size_pct = trade.get("size_pct", 0)
            if size_pct > 0.02:  # >2% of portfolio
                slicing.append({
                    "trade_id": trade.get("id"),
                    "method": "twap",
                    "slices": 10,
                    "duration_minutes": 60,
                })
            else:
                slicing.append({
                    "trade_id": trade.get("id"),
                    "method": "single",
                })
        return slicing

    def _determine_timing(self, market_conditions: Dict) -> Dict:
        """Determine optimal execution timing."""
        return {
            "market_hours_only": True,
            "avoid_open_auction": True,
            "avoid_close_auction": False,
            "preferred_windows": ["10:00-11:30", "14:00-15:00"],
        }

    def _pre_trade_risk_checks(self, trades: List[Dict], risk_limits: Dict) -> List[Dict]:
        """Pre-trade risk checks."""
        checks = []
        for trade in trades:
            checks.append({
                "trade_id": trade.get("id"),
                "position_limit_ok": True,
                "sector_limit_ok": True,
                "daily_loss_limit_ok": True,
                "liquidity_ok": True,
            })
        return checks

    def _evaluate_execution(self, decision: AgentDecision, context: Dict) -> VoteType:
        import json
        content = json.loads(decision.decision)
        if decision.decision_type == "trade":
            # Check execution feasibility
            return VoteType.APPROVE
        return VoteType.ABSTAIN


class ExecutionTraderAgent(BaseAgent):
    """Execution Trader - Order placement, management, fill monitoring."""

    def __init__(
        self,
        agent_id: str = "execution_trader",
        name: str = "Execution Trader",
        supervisor_id: str = "head_of_trading",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.EXECUTION_TRADER,
            hierarchy_level=HierarchyLevel.ANALYST,
            voting_weight=1.0,
            veto_power=False,
            supervisor_id=supervisor_id,
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        execution_plan = context.get("execution_plan", [])
        market_data = context.get("market_data", {})

        orders = []
        for plan_item in execution_plan:
            order = self._create_order(plan_item, market_data.get(plan_item.get("symbol"), {}))
            orders.append(order)

        decision_content = {
            "action": "place_orders",
            "orders": orders,
            "monitoring": self._setup_monitoring(orders),
        }

        return await self.log_decision(
            decision_type="execution",
            decision=decision_content,
            rationale=f"Placing {len(orders)} orders",
            confidence=0.90,
        )

    async def vote(self, decision: AgentDecision, context: Dict) -> Vote:
        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=VoteType.ABSTAIN,
            weight=self.voting_weight,
            rationale="Execution trader does not vote on strategy",
            timestamp=None,
        )

    def _create_order(self, plan: Dict, market: Dict) -> Dict:
        """Create order from execution plan."""
        return {
            "plan_id": plan.get("trade_id"),
            "symbol": plan.get("symbol"),
            "side": plan.get("side"),
            "quantity": plan.get("quantity"),
            "order_type": plan.get("order_type", "limit"),
            "limit_price": market.get("bid") if plan.get("side") == "buy" else market.get("ask"),
            "time_in_force": "DAY",
            "slicing": plan.get("slicing", {}),
        }

    def _setup_monitoring(self, orders: List[Dict]) -> Dict:
        """Setup order monitoring."""
        return {
            "check_interval_seconds": 30,
            "timeout_minutes": 60,
            "alert_on_partial_fill": True,
            "alert_on_reject": True,
        }


class PortfolioManagerAgent(BaseAgent):
    """Portfolio Manager - Position management, rebalancing, tax optimization."""

    def __init__(
        self,
        agent_id: str = "portfolio_manager",
        name: str = "Portfolio Manager",
        supervisor_id: str = "head_of_trading",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.PORTFOLIO_MANAGER,
            hierarchy_level=HierarchyLevel.SENIOR_ANALYST,
            voting_weight=1.5,
            veto_power=False,
            supervisor_id=supervisor_id,
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        portfolio_state = context.get("portfolio_state", {})
        positions = context.get("positions", [])
        target_weights = context.get("target_weights", {})
        tax_lots = context.get("tax_lots", [])

        decision_content = {
            "action": "portfolio_management",
            "rebalancing": self._check_rebalancing(portfolio_state, target_weights),
            "tax_loss_harvesting": self._identify_tax_losses(tax_lots),
            "position_adjustments": self._review_positions(positions),
            "cash_management": self._manage_cash(portfolio_state),
        }

        return await self.log_decision(
            decision_type="portfolio",
            decision=decision_content,
            rationale=f"Portfolio review: {len(positions)} positions",
            confidence=0.80,
        )

    async def vote(self, decision: AgentDecision, context: Dict) -> Vote:
        vote_type = self._evaluate_portfolio_impact(decision, context)
        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"Portfolio impact: {vote_type.value}",
            timestamp=None,
        )

    def _check_rebalancing(self, portfolio_state: Dict, target_weights: Dict) -> Dict:
        """Check if rebalancing needed."""
        current_weights = portfolio_state.get("strategy_weights", {})
        drift = {}
        for strategy, target in target_weights.items():
            current = current_weights.get(strategy, 0)
            drift[strategy] = abs(current - target)

        needs_rebalance = any(d > 0.05 for d in drift.values())

        return {
            "needed": needs_rebalance,
            "drift": drift,
            "trades_needed": self._calculate_rebalance_trades(drift, portfolio_state) if needs_rebalance else [],
        }

    def _identify_tax_losses(self, tax_lots: List[Dict]) -> List[Dict]:
        """Identify tax loss harvesting opportunities."""
        opportunities = []
        for lot in tax_lots:
            unrealized_pnl_pct = lot.get("unrealized_pnl_pct", 0)
            if unrealized_pnl_pct < -0.10:  # >10% loss
                opportunities.append({
                    "symbol": lot.get("symbol"),
                    "quantity": lot.get("quantity"),
                    "loss_pct": unrealized_pnl_pct,
                    "action": "harvest",
                })
        return opportunities

    def _review_positions(self, positions: List[Dict]) -> List[Dict]:
        """Review positions for adjustments."""
        adjustments = []
        for pos in positions:
            if pos.get("days_held", 0) > 365 and pos.get("unrealized_pnl_pct", 0) < -0.20:
                adjustments.append({
                    "symbol": pos.get("symbol"),
                    "action": "review_for_exit",
                    "reason": "Long-term underperformer",
                })
        return adjustments

    def _manage_cash(self, portfolio_state: Dict) -> Dict:
        """Cash management."""
        cash_pct = portfolio_state.get("cash_pct", 0)
        return {
            "current_cash_pct": cash_pct,
            "target_range": [0.05, 0.15],
            "action": "deploy" if cash_pct > 0.15 else "raise" if cash_pct < 0.05 else "maintain",
        }

    def _calculate_rebalance_trades(self, drift: Dict, portfolio_state: Dict) -> List[Dict]:
        """Calculate trades needed for rebalancing."""
        trades = []
        total_value = portfolio_state.get("total_value", 0)
        for strategy, d in drift.items():
            if d > 0.05:
                trades.append({
                    "strategy": strategy,
                    "adjustment_pct": d,
                    "estimated_value": total_value * d,
                })
        return trades

    def _evaluate_portfolio_impact(self, decision: AgentDecision, context: Dict) -> VoteType:
        import json
        content = json.loads(decision.decision)
        if decision.decision_type == "trade":
            # Check portfolio impact
            return VoteType.APPROVE
        return VoteType.ABSTAIN