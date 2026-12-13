"""Head of Research Agent - coordinates research coverage."""

from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from agents.base import BaseAgent, AgentConfig, Vote, VoteType
from models.agent import AgentDecision, AgentRole, HierarchyLevel, DecisionStatus

# Backend AgentRole enum values (must match backend/app/models/agent.py):
# CEO, CIO, CRO, CCO, PM_EQUITY, PM_FIXED_INCOME, PM_QUANT,
# ANALYST_FUNDAMENTAL, ANALYST_TECHNICAL, ANALYST_MACRO,
# TRADER_EXECUTION, RISK_ANALYST, COMPLIANCE_OFFICER


class HeadOfResearchAgent(BaseAgent):
    """Head of Research - coordinates fundamental, technical, and macro analysts."""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id="head_of_research",
            name="Head of Research",
            role=AgentRole.HEAD_OF_RESEARCH,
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
        """Head of Research deliberation on research coordination."""
        decision_content = {
            "action": "coordinate",
            "priority": "research_coverage",
            "analyst_status": context.get("analyst_status", {}),
            "report_quality": context.get("report_quality", "good"),
            "coverage_gaps": context.get("coverage_gaps", []),
        }

        rationale = "Coordinating research analysts, assigning coverage, reviewing report quality"
        confidence = 0.85

        return await self.log_decision(
            decision_type="research_coordination",
            decision=decision_content,
            rationale=rationale,
            confidence=confidence,
        )

    async def vote(
        self,
        decision: AgentDecision,
        context: Dict[str, Any],
    ) -> Vote:
        """Head of Research vote: Focus on research quality, coverage, and analyst consensus."""
        vote_type = self._evaluate_research_merit(decision, context)

        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"Head of Research evaluation: {vote_type.value}",
            timestamp=None,
        )

    def _evaluate_research_merit(self, decision: AgentDecision, context: Dict) -> VoteType:
        """Evaluate decision based on research merit."""
        if decision.decision_type in ["trade", "research"]:
            # Check research quality and analyst consensus
            report_quality = context.get("report_quality", 1.0)
            analyst_consensus = context.get("analyst_consensus", 1.0)

            if report_quality < 0.6 or analyst_consensus < 0.6:
                return VoteType.REJECT
            elif report_quality < 0.8 or analyst_consensus < 0.8:
                return VoteType.ABSTAIN

        return VoteType.APPROVE