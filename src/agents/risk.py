"""Risk Officer Agent - Position limits, VaR, stress tests."""

from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.base import BaseAgent, AgentConfig, Vote, VoteType
from src.models.agent import AgentDecision, AgentRole, HierarchyLevel, DecisionStatus


class RiskOfficerAgent(BaseAgent):
    """
    Risk Officer - Position limits, VaR, stress testing, risk monitoring.
    Reports to CFO.
    """

    def __init__(
        self,
        agent_id: str = "risk_officer",
        name: str = "Risk Officer",
        supervisor_id: str = "cfo",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.RISK_OFFICER,
            hierarchy_level=HierarchyLevel.DEPARTMENT_HEAD,
            voting_weight=2.0,
            veto_power=True,  # Can veto on risk grounds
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
        Risk Officer deliberation: Risk assessment, limit checking, stress tests.
        """
        portfolio_state = context.get("portfolio_state", {})
        positions = context.get("positions", [])
        proposed_trades = context.get("proposed_trades", [])
        market_data = context.get("market_data", {})

        decision_content = {
            "action": "risk_assessment",
            "portfolio_risk": self._assess_portfolio_risk(portfolio_state, positions, market_data),
            "position_limits": self._check_position_limits(positions, proposed_trades),
            "var_analysis": self._calculate_var(portfolio_state, positions, market_data),
            "stress_test_results": self._run_stress_tests(portfolio_state, positions, market_data),
            "concentration_risk": self._check_concentration(positions),
            "liquidity_risk": self._assess_liquidity(positions, market_data),
            "approvals": self._evaluate_proposals(proposed_trades, portfolio_state),
        }

        rationale = self._generate_rationale(decision_content)
        confidence = 0.90  # High confidence in risk calculations

        return await self.log_decision(
            decision_type="risk",
            decision=decision_content,
            rationale=rationale,
            confidence=confidence,
        )

    async def vote(
        self,
        decision: AgentDecision,
        context: Dict[str, Any],
    ) -> Vote:
        """Risk Officer vote: Veto if risk limits breached."""
        vote_type = self._evaluate_risk(decision, context)

        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"Risk assessment: {vote_type.value}",
            timestamp=None,
        )

    def _assess_portfolio_risk(
        self,
        portfolio_state: Dict,
        positions: List[Dict],
        market_data: Dict,
    ) -> Dict[str, Any]:
        """Comprehensive portfolio risk assessment."""
        total_value = portfolio_state.get("total_value", 1_000_000)
        invested = portfolio_state.get("invested_value", 0)
        cash = portfolio_state.get("cash_balance", 0)

        # Calculate portfolio volatility (simplified)
        portfolio_vol = self._estimate_portfolio_volatility(positions, market_data)

        return {
            "total_value": total_value,
            "invested_pct": invested / total_value if total_value > 0 else 0,
            "cash_pct": cash / total_value if total_value > 0 else 0,
            "estimated_volatility": portfolio_vol,
            "risk_score": self._calculate_risk_score(portfolio_state, positions),
        }

    def _check_position_limits(
        self,
        positions: List[Dict],
        proposed_trades: List[Dict],
    ) -> Dict[str, Any]:
        """Check position limits against rules."""
        violations = []
        warnings = []

        for pos in positions:
            pct = pos.get("portfolio_pct", 0)
            if pct > 0.15:
                violations.append(f"Position {pos.get('symbol')} exceeds 15% limit: {pct:.1%}")
            elif pct > 0.10:
                warnings.append(f"Position {pos.get('symbol')} exceeds 10% guideline: {pct:.1%}")

        # Check proposed trades
        for trade in proposed_trades:
            projected_pct = trade.get("projected_portfolio_pct", 0)
            if projected_pct > 0.15:
                violations.append(f"Proposed trade would exceed 15% limit: {projected_pct:.1%}")

        return {
            "violations": violations,
            "warnings": warnings,
            "within_limits": len(violations) == 0,
        }

    def _calculate_var(
        self,
        portfolio_state: Dict,
        positions: List[Dict],
        market_data: Dict,
    ) -> Dict[str, float]:
        """Calculate Value at Risk (simplified parametric VaR)."""
        total_value = portfolio_state.get("total_value", 1_000_000)
        portfolio_vol = self._estimate_portfolio_volatility(positions, market_data)

        # Parametric VaR (assuming normal distribution)
        import math
        var_95 = total_value * portfolio_vol * 1.645 * math.sqrt(1/252)  # Daily 95% VaR
        var_99 = total_value * portfolio_vol * 2.326 * math.sqrt(1/252)  # Daily 99% VaR

        return {
            "var_95_1d": var_95,
            "var_99_1d": var_99,
            "var_95_10d": var_95 * math.sqrt(10),
            "var_99_10d": var_99 * math.sqrt(10),
            "portfolio_volatility": portfolio_vol,
        }

    def _run_stress_tests(
        self,
        portfolio_state: Dict,
        positions: List[Dict],
        market_data: Dict,
    ) -> Dict[str, Any]:
        """Run stress test scenarios."""
        total_value = portfolio_state.get("total_value", 1_000_000)

        scenarios = {
            "market_crash_20pct": -0.20,
            "market_crash_30pct": -0.30,
            "sector_rotation": -0.10,  # Specific sectors hit
            "rate_shock_200bps": -0.05,  # Rate sensitive positions
            "liquidity_crisis": -0.15,
        }

        results = {}
        for name, shock in scenarios.items():
            # Simplified: apply shock to equity positions
            equity_value = sum(
                p.get("market_value", 0) for p in positions
                if p.get("instrument_type") == "equity"
            )
            loss = equity_value * abs(shock)
            results[name] = {
                "portfolio_loss": loss,
                "loss_pct": loss / total_value if total_value > 0 else 0,
                "survives": (loss / total_value) < 0.20,  # 20% max loss threshold
            }

        return {
            "scenarios": results,
            "worst_case": min(results.values(), key=lambda x: x["loss_pct"]),
            "all_survive": all(r["survives"] for r in results.values()),
        }

    def _check_concentration(self, positions: List[Dict]) -> Dict[str, Any]:
        """Check concentration risk."""
        sector_exposure = {}
        total_value = sum(p.get("market_value", 0) for p in positions)

        for pos in positions:
            sector = pos.get("sector", "Unknown")
            value = pos.get("market_value", 0)
            sector_exposure[sector] = sector_exposure.get(sector, 0) + value

        sector_pct = {s: v / total_value for s, v in sector_exposure.items()} if total_value > 0 else {}

        violations = [s for s, pct in sector_pct.items() if pct > 0.30]
        warnings = [s for s, pct in sector_pct.items() if pct > 0.20]

        return {
            "sector_exposure_pct": sector_pct,
            "violations": violations,
            "warnings": warnings,
            "hhi": sum(p**2 for p in sector_pct.values()),  # Herfindahl-Hirschman Index
        }

    def _assess_liquidity(self, positions: List[Dict], market_data: Dict) -> Dict[str, Any]:
        """Assess portfolio liquidity."""
        total_value = sum(p.get("market_value", 0) for p in positions)
        liquid_value = sum(
            p.get("market_value", 0) for p in positions
            if p.get("avg_daily_volume", 0) > p.get("market_value", 0) * 0.01  # Can sell 1% ADV
        )

        return {
            "total_value": total_value,
            "liquid_value": liquid_value,
            "liquid_pct": liquid_value / total_value if total_value > 0 else 1.0,
            "days_to_liquidate": self._estimate_liquidation_days(positions),
        }

    def _evaluate_proposals(
        self,
        proposed_trades: List[Dict],
        portfolio_state: Dict,
    ) -> List[Dict]:
        """Evaluate proposed trades for risk."""
        approvals = []
        for trade in proposed_trades:
            risk_score = self._score_trade_risk(trade, portfolio_state)
            approved = risk_score < 0.7  # Threshold
            approvals.append({
                "trade_id": trade.get("id"),
                "approved": approved,
                "risk_score": risk_score,
                "conditions": [] if approved else ["Reduce size", "Add stop loss"],
            })
        return approvals

    def _estimate_portfolio_volatility(self, positions: List[Dict], market_data: Dict) -> float:
        """Estimate portfolio volatility (simplified)."""
        if not positions:
            return 0.15  # Default 15% annual vol

        # Weighted average of individual volatilities
        total_value = sum(p.get("market_value", 0) for p in positions)
        if total_value == 0:
            return 0.15

        weighted_vol = sum(
            (p.get("market_value", 0) / total_value) * p.get("volatility", 0.25)
            for p in positions
        )
        return weighted_vol

    def _calculate_risk_score(self, portfolio_state: Dict, positions: List[Dict]) -> float:
        """Calculate overall risk score (0-1)."""
        score = 0.0
        invested_pct = portfolio_state.get("invested_value", 0) / portfolio_state.get("total_value", 1)
        score += invested_pct * 0.3  # Invested percentage
        score += min(1.0, len(positions) / 30) * 0.2  # Number of positions
        # Add more factors...
        return min(1.0, score)

    def _estimate_liquidation_days(self, positions: List[Dict]) -> int:
        """Estimate days to liquidate portfolio."""
        max_days = 1
        for pos in positions:
            adv = pos.get("avg_daily_volume", 1)
            position_value = pos.get("market_value", 0)
            if adv > 0 and position_value > 0:
                days = position_value / (adv * pos.get("current_price", 1) * 0.1)  # 10% of ADV
                max_days = max(max_days, int(days))
        return min(max_days, 30)

    def _score_trade_risk(self, trade: Dict, portfolio_state: Dict) -> float:
        """Score trade risk (0-1, higher = riskier)."""
        score = 0.0
        size_pct = trade.get("projected_portfolio_pct", 0)
        score += min(1.0, size_pct / 0.10) * 0.4  # Position size
        score += (1 - trade.get("conviction", 0.5)) * 0.3  # Low conviction
        score += trade.get("volatility", 0.25) * 0.3  # Volatility
        return min(1.0, score)

    def _generate_rationale(self, decision: Dict) -> str:
        return (
            f"Risk assessment: portfolio_risk={decision['portfolio_risk']['risk_score']:.2f}, "
            f"var_95={decision['var_analysis']['var_95_1d']:.0f}, "
            f"concentration_violations={len(decision['concentration_risk']['violations'])}, "
            f"stress_tests_pass={decision['stress_test_results']['all_survive']}"
        )

    def _evaluate_risk(self, decision: AgentDecision, context: Dict) -> VoteType:
        """Evaluate decision from risk perspective."""
        import json
        content = json.loads(decision.decision)

        # Check if decision increases risk beyond limits
        if decision.decision_type == "trade":
            risk_score = content.get("risk_score", 0)
            if risk_score > 0.8:
                return VoteType.REJECT
            elif risk_score > 0.6:
                return VoteType.ABSTAIN

        # Veto power for risk limit breaches
        if self.veto_power and decision.decision_type in ["trade", "allocation"]:
            portfolio_risk = context.get("portfolio_state", {}).get("risk_score", 0)
            if portfolio_risk > 0.8:
                return VoteType.REJECT

        return VoteType.APPROVE