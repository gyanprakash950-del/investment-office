"""Compliance Officer Agent - RBI/SEBI compliance, audit trail."""

from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from agents.base import BaseAgent, AgentConfig, Vote, VoteType
from models.agent import AgentDecision, AgentRole, HierarchyLevel, DecisionStatus

# Backend AgentRole enum values (must match backend/app/models/agent.py):
# CEO, CIO, CRO, CCO, PM_EQUITY, PM_FIXED_INCOME, PM_QUANT,
# ANALYST_FUNDAMENTAL, ANALYST_TECHNICAL, ANALYST_MACRO,
# TRADER_EXECUTION, RISK_ANALYST, COMPLIANCE_OFFICER


class ComplianceOfficerAgent(BaseAgent):
    """
    Compliance Officer - RBI/SEBI regulatory compliance, audit trail, insider trading checks.
    Reports to CEO. Has veto power on compliance grounds.
    """

    def __init__(
        self,
        agent_id: str = "compliance_officer",
        name: str = "Compliance Officer",
        supervisor_id: str = "ceo",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.COMPLIANCE_OFFICER,
            hierarchy_level=HierarchyLevel.DEPARTMENT_HEAD,
            voting_weight=2.0,
            veto_power=True,  # Veto on compliance grounds
            supervisor_id=supervisor_id,
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        proposed_trades = context.get("proposed_trades", [])
        portfolio_state = context.get("portfolio_state", {})
        positions = context.get("positions", [])
        corporate_actions = context.get("corporate_actions", [])

        decision_content = {
            "action": "compliance_check",
            "trade_compliance": self._check_trade_compliance(proposed_trades, portfolio_state),
            "position_compliance": self._check_position_compliance(positions),
            "insider_trading_check": self._check_insider_trading(proposed_trades, corporate_actions),
            "disclosure_requirements": self._check_disclosures(positions),
            "trading_window": self._check_trading_window(),
            "regulatory_filings": self._check_filings(portfolio_state),
            "approvals": self._evaluate_proposals(proposed_trades, portfolio_state),
        }

        return await self.log_decision(
            decision_type="compliance",
            decision=decision_content,
            rationale=f"Compliance review: {len(proposed_trades)} trades, {len(positions)} positions",
            confidence=0.95,
        )

    async def vote(self, decision: AgentDecision, context: Dict) -> Vote:
        """Compliance vote: Veto on any regulatory violation."""
        vote_type = self._evaluate_compliance(decision, context)

        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"Compliance: {vote_type.value}",
            timestamp=None,
        )

    def _check_trade_compliance(self, trades: List[Dict], portfolio_state: Dict) -> Dict:
        """Check trades for compliance violations."""
        violations = []
        warnings = []

        for trade in trades:
            symbol = trade.get("symbol")
            side = trade.get("side")
            quantity = trade.get("quantity", 0)
            price = trade.get("price", 0)
            value = quantity * price

            # Check position limits (SEBI: 10% single stock for MF, but we're personal)
            portfolio_value = portfolio_state.get("total_value", 1_000_000)
            position_pct = value / portfolio_value if portfolio_value > 0 else 0

            if position_pct > 0.10:
                violations.append(f"{symbol}: Position would exceed 10% limit ({position_pct:.1%})")

            # Check for restricted securities
            if self._is_restricted(symbol):
                violations.append(f"{symbol}: Security on restricted list")

            # Check for trading window closure
            if self._is_window_closed(symbol):
                violations.append(f"{symbol}: Trading window closed")

        return {
            "violations": violations,
            "warnings": warnings,
            "compliant": len(violations) == 0,
        }

    def _check_position_compliance(self, positions: List[Dict]) -> Dict:
        """Check existing positions for compliance."""
        violations = []
        warnings = []

        for pos in positions:
            symbol = pos.get("symbol")
            pct = pos.get("portfolio_pct", 0)

            # SEBI disclosure threshold: 5%
            if pct >= 0.05:
                warnings.append(f"{symbol}: Approaching 5% disclosure threshold ({pct:.1%})")

            # Bulk deal threshold: 0.5%
            if pct >= 0.005:
                warnings.append(f"{symbol}: Bulk deal reporting threshold reached ({pct:.1%})")

            # Block deal threshold: 5%
            if pct >= 0.05:
                violations.append(f"{symbol}: Block deal threshold exceeded ({pct:.1%})")

        return {
            "violations": violations,
            "warnings": warnings,
            "compliant": len(violations) == 0,
        }

    def _check_insider_trading(
        self,
        trades: List[Dict],
        corporate_actions: List[Dict],
    ) -> Dict:
        """Check for insider trading violations."""
        violations = []

        # Build map of symbols with upcoming corporate actions
        ca_symbols = {ca.get("symbol") for ca in corporate_actions if ca.get("type") in ["results", "dividend", "bonus", "split", "merger"]}

        for trade in trades:
            symbol = trade.get("symbol")
            if symbol in ca_symbols:
                # Check if trade is within restricted window (48h before to 24h after results)
                violations.append(f"{symbol}: Trade during corporate action window")

        return {
            "violations": violations,
            "clear": len(violations) == 0,
        }

    def _check_disclosures(self, positions: List[Dict]) -> Dict:
        """Check disclosure requirements."""
        required_disclosures = []

        for pos in positions:
            pct = pos.get("portfolio_pct", 0)
            symbol = pos.get("symbol")

            if pct >= 0.05:
                required_disclosures.append({
                    "symbol": symbol,
                    "type": "shareholding_5pct",
                    "deadline": "T+2",
                    "regulation": "SEBI SAST Reg 29",
                })
            elif pct >= 0.02:
                required_disclosures.append({
                    "symbol": symbol,
                    "type": "shareholding_2pct",
                    "deadline": "T+2",
                    "regulation": "SEBI SAST Reg 29",
                })

        return {
            "required": required_disclosures,
            "pending": len(required_disclosures),
        }

    def _check_trading_window(self) -> Dict:
        """Check if trading window is open."""
        # Simplified: check if we're in a blackout period
        from datetime import datetime
        now = datetime.now()

        # Example: Quarterly results blackout (would be populated from calendar)
        blackout_periods = [
            # (start_date, end_date, reason)
        ]

        is_closed = any(start <= now <= end for start, end, _ in blackout_periods)

        return {
            "window_open": not is_closed,
            "reason": "Trading window open" if not is_closed else "Blackout period active",
        }

    def _check_filings(self, portfolio_state: Dict) -> Dict:
        """Check regulatory filing requirements."""
        filings = []

        total_value = portfolio_state.get("total_value", 0)
        if total_value > 10_00_00_000:  # 10 Cr
            filings.append({
                "type": "large_portfolio_reporting",
                "regulation": "SEBI",
                "frequency": "quarterly",
            })

        return {
            "required_filings": filings,
            "upcoming_deadlines": [],
        }

    def _evaluate_proposals(self, trades: List[Dict], portfolio_state: Dict) -> List[Dict]:
        """Evaluate trade proposals for compliance."""
        approvals = []
        for trade in trades:
            violations = []

            # Run all checks
            trade_compliance = self._check_trade_compliance([trade], portfolio_state)
            violations.extend(trade_compliance["violations"])

            approvals.append({
                "trade_id": trade.get("id"),
                "approved": len(violations) == 0,
                "violations": violations,
                "conditions": [] if not violations else ["Resolve violations before execution"],
            })

        return approvals

    def _is_restricted(self, symbol: str) -> bool:
        """Check if symbol is on restricted list."""
        # Would check against SEBI/RBI restricted lists
        restricted = []  # Populated from SEBI database
        return symbol in restricted

    def _is_window_closed(self, symbol: str) -> bool:
        """Check if trading window is closed for symbol."""
        # Would check corporate action calendar
        return False

    def _evaluate_compliance(self, decision: AgentDecision, context: Dict) -> VoteType:
        """Evaluate decision for compliance."""
        import json
        content = json.loads(decision.decision)

        # Veto on any compliance violation
        if self.veto_power:
            if decision.decision_type in ["trade", "execution"]:
                trade_compliance = content.get("trade_compliance", {})
                if not trade_compliance.get("compliant", True):
                    return VoteType.REJECT

        return VoteType.APPROVE