"""CFO Agent - Capital allocation and risk budgeting."""

from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from agents.base import BaseAgent, AgentConfig, Vote, VoteType, Message
from models.agent import AgentDecision, AgentRole, HierarchyLevel, DecisionStatus

# Backend AgentRole enum values (must match backend/app/models/agent.py):
# CEO, CIO, CRO, CCO, PM_EQUITY, PM_FIXED_INCOME, PM_QUANT,
# ANALYST_FUNDAMENTAL, ANALYST_TECHNICAL, ANALYST_MACRO,
# TRADER_EXECUTION, RISK_ANALYST, COMPLIANCE_OFFICER


class CFOAgent(BaseAgent):
    """
    Chief Financial Officer - Capital allocation, risk budgeting, performance attribution.
    Reports to CEO. Supervises Risk Officer.
    """

    def __init__(
        self,
        agent_id: str = "cfo",
        name: str = "Chief Financial Officer",
        supervisor_id: str = "ceo",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.CFO,
            hierarchy_level=HierarchyLevel.C_LEVEL,
            voting_weight=2.5,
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
        """
        CFO deliberation: Capital allocation, risk budgeting, performance analysis.
        """
        portfolio_state = context.get("portfolio_state", {})
        risk_assessment = context.get("risk_assessment", {})
        performance = context.get("performance", {})
        ceo_directives = context.get("ceo_directives", {})

        decision_content = {
            "action": "capital_allocation",
            "risk_budget": self._calculate_risk_budget(portfolio_state, risk_assessment),
            "strategy_allocation": self._allocate_to_strategies(portfolio_state, ceo_directives),
            "cash_management": self._manage_cash(portfolio_state),
            "performance_attribution": self._attribute_performance(performance),
            "rebalancing_needed": self._check_rebalancing(portfolio_state),
        }

        rationale = self._generate_rationale(context, decision_content)
        confidence = self._calculate_confidence(context)

        return await self.log_decision(
            decision_type="allocation",
            decision=decision_content,
            rationale=rationale,
            confidence=confidence,
        )

    async def vote(
        self,
        decision: AgentDecision,
        context: Dict[str, Any],
    ) -> Vote:
        """CFO vote: Focus on capital efficiency and risk-adjusted returns."""
        vote_type = self._evaluate_financial_merit(decision, context)

        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"CFO financial evaluation: {vote_type.value}",
            timestamp=None,
        )

    def _calculate_risk_budget(self, portfolio_state: Dict, risk_assessment: Dict) -> Dict[str, float]:
        """Calculate risk budget allocation."""
        total_value = portfolio_state.get("total_value", 1_000_000)
        var_95 = risk_assessment.get("var_95", 0.02)
        max_drawdown = risk_assessment.get("max_drawdown", 0.10)

        # Risk budget = total capital * risk tolerance
        risk_capital = total_value * 0.15  # 15% of capital at risk

        return {
            "total_risk_budget": float(risk_capital),
            "var_limit": float(var_95),
            "max_drawdown_limit": float(max_drawdown),
            "per_strategy_budget": {
                "core_fundamental": 0.50,
                "tactical_momentum": 0.25,
                "event_driven": 0.15,
                "macro_thematic": 0.10,
            },
        }

    def _allocate_to_strategies(self, portfolio_state: Dict, ceo_directives: Dict) -> Dict[str, float]:
        """Allocate capital to strategies based on CEO directives and performance."""
        base_allocation = ceo_directives.get("capital_allocation", {
            "core_fundamental": 0.50,
            "tactical_momentum": 0.25,
            "event_driven": 0.15,
            "macro_thematic": 0.10,
        })

        # Adjust based on strategy performance
        performance = portfolio_state.get("strategy_performance", {})
        adjusted = {}
        for strategy, base_pct in base_allocation.items():
            perf = performance.get(strategy, {})
            sharpe = perf.get("sharpe", 1.0)
            # Increase allocation to better performing strategies (capped)
            adj_factor = min(1.2, max(0.8, sharpe))
            adjusted[strategy] = base_pct * adj_factor

        # Normalize
        total = sum(adjusted.values())
        return {k: v / total for k, v in adjusted.items()}

    def _manage_cash(self, portfolio_state: Dict) -> Dict[str, Any]:
        """Cash management decisions."""
        cash_pct = portfolio_state.get("cash_pct", 0.2)
        target_cash = 0.10  # Target 10% cash

        return {
            "current_cash_pct": cash_pct,
            "target_cash_pct": target_cash,
            "action": "deploy" if cash_pct > target_cash * 1.5 else "hold" if cash_pct > target_cash else "raise",
            "amount": portfolio_state.get("total_value", 0) * max(0, cash_pct - target_cash),
        }

    def _attribute_performance(self, performance: Dict) -> Dict[str, Any]:
        """Performance attribution analysis."""
        return {
            "total_return": performance.get("total_return", 0),
            "attribution": {
                "asset_allocation": performance.get("allocation_effect", 0),
                "security_selection": performance.get("selection_effect", 0),
                "interaction": performance.get("interaction_effect", 0),
            },
            "by_strategy": performance.get("by_strategy", {}),
            "by_sector": performance.get("by_sector", {}),
        }

    def _check_rebalancing(self, portfolio_state: Dict) -> Dict[str, Any]:
        """Check if rebalancing is needed."""
        current_weights = portfolio_state.get("strategy_weights", {})
        target_weights = portfolio_state.get("target_weights", {})
        threshold = 0.05  # 5% drift threshold

        drift = {}
        for strategy in target_weights:
            current = current_weights.get(strategy, 0)
            target = target_weights.get(strategy, 0)
            drift[strategy] = abs(current - target)

        needs_rebalance = any(d > threshold for d in drift.values())

        return {
            "needed": needs_rebalance,
            "drift": drift,
            "threshold": threshold,
        }

    def _generate_rationale(self, context: Dict, decision: Dict) -> str:
        return (
            f"Capital allocation: risk_budget={decision['risk_budget']['total_risk_budget']:.0f}, "
            f"strategies={len(decision['strategy_allocation'])}, "
            f"rebalance={decision['rebalancing_needed']['needed']}"
        )

    def _calculate_confidence(self, context: Dict) -> float:
        return 0.80

    def _evaluate_financial_merit(self, decision: AgentDecision, context: Dict) -> VoteType:
        """Evaluate decision based on financial merit."""
        # Check risk-adjusted return
        if decision.decision_type == "trade":
            import json
            content = json.loads(decision.decision)
            risk_reward = content.get("risk_reward", 0)
            if risk_reward < 1.5:
                return VoteType.REJECT
            elif risk_reward < 2.0:
                return VoteType.ABSTAIN
        return VoteType.APPROVE