"""CTO Agent - Chief Technology Officer."""

from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from agents.base import BaseAgent, AgentConfig, Vote, VoteType
from models.agent import AgentDecision, AgentRole, HierarchyLevel, DecisionStatus

# Backend AgentRole enum values (must match backend/app/models/agent.py):
# CEO, CIO, CRO, CCO, PM_EQUITY, PM_FIXED_INCOME, PM_QUANT,
# ANALYST_FUNDAMENTAL, ANALYST_TECHNICAL, ANALYST_MACRO,
# TRADER_EXECUTION, RISK_ANALYST, COMPLIANCE_OFFICER


class CTOAgent(BaseAgent):
    """Chief Technology Officer - manages data pipelines, infrastructure, and technical architecture."""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id="cto",
            name="Chief Technology Officer",
            role=AgentRole.CTO,
            hierarchy_level=HierarchyLevel.C_LEVEL,
            voting_weight=1.5,
            veto_power=False,
            supervisor_id="ceo",
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[list] = None,
    ) -> AgentDecision:
        """CTO deliberation on technical matters."""
        # CTO focuses on: data quality, system uptime, technical debt, infrastructure
        decision_content = {
            "action": "monitor",
            "priority": "technical_health",
            "data_quality_score": context.get("data_quality", 0.9),
            "system_uptime": context.get("uptime", 0.999),
            "api_health": context.get("api_health", {}),
            "infrastructure_status": "operational",
        }

        rationale = "Monitoring data pipelines, API health, and system reliability"
        confidence = 0.85

        return await self.log_decision(
            decision_type="technical_oversight",
            decision=decision_content,
            rationale=rationale,
            confidence=confidence,
        )

    async def vote(
        self,
        decision: AgentDecision,
        context: Dict[str, Any],
    ) -> Vote:
        """CTO vote: Focus on technical feasibility, data quality, and system reliability."""
        vote_type = self._evaluate_technical_merit(decision, context)

        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"CTO technical evaluation: {vote_type.value}",
            timestamp=None,
        )

    def _evaluate_technical_merit(self, decision: AgentDecision, context: Dict) -> VoteType:
        """Evaluate decision based on technical merit."""
        # Check if decision involves technical implementation
        if decision.decision_type in ["trade", "technical"]:
            # Verify data quality and system readiness
            data_quality = context.get("data_quality", 1.0)
            system_health = context.get("system_health", 1.0)

            if data_quality < 0.7 or system_health < 0.8:
                return VoteType.REJECT
            elif data_quality < 0.85 or system_health < 0.9:
                return VoteType.ABSTAIN

        return VoteType.APPROVE