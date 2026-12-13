"""CEO Agent - Final authority and strategic direction."""

from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from agents.base import BaseAgent, AgentConfig, Vote, VoteType, Message
from models.agent import AgentDecision, AgentRole, HierarchyLevel, DecisionStatus

# Backend AgentRole enum values (must match backend/app/models/agent.py):
# CEO, CIO, CRO, CCO, PM_EQUITY, PM_FIXED_INCOME, PM_QUANT,
# ANALYST_FUNDAMENTAL, ANALYST_TECHNICAL, ANALYST_MACRO,
# TRADER_EXECUTION, RISK_ANALYST, COMPLIANCE_OFFICER


class CEOAgent(BaseAgent):
    """
    Chief Executive Officer - Final authority on all decisions.
    Sets strategic direction, approves major allocations, resolves deadlocks.
    """

    def __init__(
        self,
        agent_id: str = "ceo",
        name: str = "Chief Executive Officer",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.CEO,
            hierarchy_level=HierarchyLevel.CEO,
            voting_weight=3.0,
            veto_power=True,
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        """
        CEO deliberation: Reviews all inputs, makes final strategic decisions.
        Considers: portfolio risk, capital allocation, strategic positioning.
        """
        # Analyze context
        portfolio_state = context.get("portfolio_state", {})
        risk_assessment = context.get("risk_assessment", {})
        research_summary = context.get("research_summary", {})
        proposals = context.get("proposals", [])

        # CEO logic: strategic overview
        decision_content = {
            "action": "strategic_review",
            "portfolio_direction": self._determine_direction(portfolio_state, risk_assessment),
            "capital_allocation": self._allocate_capital(portfolio_state, proposals),
            "risk_posture": self._set_risk_posture(risk_assessment),
            "approved_proposals": self._filter_proposals(proposals, previous_decisions),
            "directives": self._generate_directives(context),
        }

        rationale = self._generate_rationale(context, decision_content)
        confidence = self._calculate_confidence(context, previous_decisions)

        return await self.log_decision(
            decision_type="strategic",
            decision=decision_content,
            rationale=rationale,
            confidence=confidence,
        )

    async def vote(
        self,
        decision: AgentDecision,
        context: Dict[str, Any],
    ) -> Vote:
        """CEO vote: Final approval/veto power."""
        # CEO reviews all aspects
        vote_type = self._evaluate_decision(decision, context)

        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"CEO evaluation: {vote_type.value}",
            timestamp=None,
        )

    def _determine_direction(self, portfolio_state: Dict, risk_assessment: Dict) -> str:
        """Determine strategic portfolio direction."""
        drawdown = risk_assessment.get("current_drawdown", 0)
        var_95 = risk_assessment.get("var_95", 0)

        if drawdown > 0.10 or var_95 > 0.05:
            return "defensive"
        elif drawdown < 0.03 and var_95 < 0.02:
            return "aggressive"
        return "balanced"

    def _allocate_capital(self, portfolio_state: Dict, proposals: List) -> Dict[str, float]:
        """Determine capital allocation across strategies."""
        total_capital = portfolio_state.get("total_value", 1_000_000)
        cash_pct = portfolio_state.get("cash_pct", 0.5)

        # Base allocation from config
        base_allocation = {
            "core_fundamental": 0.50,
            "tactical_momentum": 0.25,
            "event_driven": 0.15,
            "macro_thematic": 0.10,
        }

        # Adjust based on market conditions
        if cash_pct > 0.7:
            # More cash - be more aggressive in deployment
            return {k: v * 1.1 for k, v in base_allocation.items()}
        elif cash_pct < 0.2:
            # Less cash - defensive
            return {k: v * 0.9 for k, v in base_allocation.items()}

        return base_allocation

    def _set_risk_posture(self, risk_assessment: Dict) -> Dict[str, Any]:
        """Set risk management posture."""
        return {
            "max_position_size": 0.10,
            "max_sector_exposure": 0.30,
            "daily_loss_limit": 0.02,
            "max_drawdown": 0.15,
            "stop_loss_tightening": risk_assessment.get("volatility", 0) > 0.02,
        }

    def _filter_proposals(self, proposals: List, previous_decisions: Optional[List]) -> List[Dict]:
        """Filter and approve proposals based on strategic alignment."""
        approved = []
        for prop in proposals:
            if self._aligns_with_strategy(prop):
                approved.append({
                    "proposal_id": prop.get("id"),
                    "action": "approve",
                    "allocation": prop.get("requested_allocation", 0),
                })
            else:
                approved.append({
                    "proposal_id": prop.get("id"),
                    "action": "reject",
                    "reason": "Strategic misalignment",
                })
        return approved

    def _aligns_with_strategy(self, proposal: Dict) -> bool:
        """Check if proposal aligns with current strategy."""
        # Simplified alignment check
        return True

    def _generate_directives(self, context: Dict) -> List[Dict]:
        """Generate directives for subordinate agents."""
        return [
            {"to": "cfo", "directive": "Review capital allocation and risk budget"},
            {"to": "risk_officer", "directive": "Update VaR models and stress tests"},
            {"to": "head_of_research", "directive": "Focus on sectors aligned with strategy"},
            {"to": "head_of_trading", "directive": "Execute approved rebalancing"},
        ]

    def _generate_rationale(self, context: Dict, decision: Dict) -> str:
        """Generate human-readable rationale."""
        return (
            f"Strategic review based on portfolio state: "
            f"direction={decision['portfolio_direction']}, "
            f"risk_posture={decision['risk_posture']}, "
            f"proposals_reviewed={len(decision['approved_proposals'])}"
        )

    def _calculate_confidence(self, context: Dict, previous_decisions: Optional[List]) -> float:
        """Calculate confidence in decision."""
        base_confidence = 0.85
        if previous_decisions:
            # Higher confidence if consistent with previous decisions
            return min(0.95, base_confidence + 0.05)
        return base_confidence

    def _evaluate_decision(self, decision: AgentDecision, context: Dict) -> VoteType:
        """Evaluate another agent's decision."""
        # CEO has veto power - can reject any decision
        confidence = decision.confidence
        if confidence < 0.5:
            return VoteType.REJECT
        elif confidence < 0.7:
            return VoteType.ABSTAIN
        return VoteType.APPROVE