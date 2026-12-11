"""Research Analyst Agents - Fundamental, Technical, Macro."""

from abc import ABC
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.base import BaseAgent, AgentConfig, Vote, VoteType
from src.models.agent import AgentDecision, AgentRole, HierarchyLevel, DecisionStatus


class ResearchAnalystBase(BaseAgent, ABC):
    """Base class for research analysts."""

    def __init__(
        self,
        agent_id: str,
        name: str,
        role: AgentRole,
        supervisor_id: str = "head_of_research",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=role,
            hierarchy_level=HierarchyLevel.ANALYST,
            voting_weight=1.0,
            veto_power=False,
            supervisor_id=supervisor_id,
            config=config,
            db_session=db_session,
        )


class FundamentalAnalystAgent(ResearchAnalystBase):
    """Fundamental Analyst - Financial statement analysis, valuation."""

    def __init__(
        self,
        agent_id: str = "fundamental_analyst",
        name: str = "Fundamental Analyst",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.FUNDAMENTAL_ANALYST,
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        symbols = context.get("symbols", [])
        fundamentals = context.get("fundamentals", {})
        market_data = context.get("market_data", {})

        analyses = []
        for symbol in symbols:
            analysis = self._analyze_fundamentals(symbol, fundamentals.get(symbol, {}), market_data.get(symbol, {}))
            analyses.append(analysis)

        decision_content = {
            "action": "fundamental_analysis",
            "analyses": analyses,
            "recommendations": [a for a in analyses if a["recommendation"] != "hold"],
            "watchlist": [a for a in analyses if a["recommendation"] == "watch"],
        }

        return await self.log_decision(
            decision_type="research",
            decision=decision_content,
            rationale=f"Analyzed {len(symbols)} symbols fundamentally",
            confidence=0.75,
        )

    async def vote(self, decision: AgentDecision, context: Dict) -> Vote:
        vote_type = self._evaluate_fundamental_merit(decision, context)
        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"Fundamental view: {vote_type.value}",
            timestamp=None,
        )

    def _analyze_fundamentals(self, symbol: str, fundamental: Dict, market: Dict) -> Dict:
        """Analyze fundamental data for a symbol."""
        pe = fundamental.get("pe_ratio", 0)
        pb = fundamental.get("pb_ratio", 0)
        roe = fundamental.get("roe", 0)
        debt_equity = fundamental.get("debt_to_equity", 0)
        revenue_growth = fundamental.get("revenue_growth", 0)
        earnings_growth = fundamental.get("earnings_growth", 0)
        current_price = market.get("last", 0)
        target_price = fundamental.get("target_price", current_price * 1.15)

        score = 0
        reasons = []

        # Valuation
        if pe and 0 < pe < 15:
            score += 2
            reasons.append("Attractive P/E")
        elif pe and pe > 30:
            score -= 1
            reasons.append("Expensive P/E")

        # Quality
        if roe > 0.15:
            score += 2
            reasons.append("High ROE")
        if debt_equity < 0.5:
            score += 1
            reasons.append("Low debt")

        # Growth
        if revenue_growth > 0.10:
            score += 1
            reasons.append("Revenue growth")
        if earnings_growth > 0.15:
            score += 2
            reasons.append("Earnings growth")

        # Target price upside
        upside = (target_price - current_price) / current_price if current_price > 0 else 0
        if upside > 0.20:
            score += 2
            reasons.append(f"High upside: {upside:.1%}")

        recommendation = "buy" if score >= 4 else "hold" if score >= 1 else "sell" if score <= -2 else "watch"

        return {
            "symbol": symbol,
            "score": score,
            "recommendation": recommendation,
            "target_price": target_price,
            "current_price": current_price,
            "upside_pct": upside,
            "key_metrics": {
                "pe": pe, "pb": pb, "roe": roe,
                "debt_equity": debt_equity,
                "revenue_growth": revenue_growth,
                "earnings_growth": earnings_growth,
            },
            "reasons": reasons,
        }

    def _evaluate_fundamental_merit(self, decision: AgentDecision, context: Dict) -> VoteType:
        import json
        content = json.loads(decision.decision)
        if decision.decision_type == "trade":
            symbol = content.get("symbol")
            # Would check our fundamental view on this symbol
            return VoteType.APPROVE
        return VoteType.ABSTAIN


class TechnicalAnalystAgent(ResearchAnalystBase):
    """Technical Analyst - Chart patterns, indicators, momentum."""

    def __init__(
        self,
        agent_id: str = "technical_analyst",
        name: str = "Technical Analyst",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.TECHNICAL_ANALYST,
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        symbols = context.get("symbols", [])
        quotes = context.get("quotes", {})
        indicators = context.get("technical_indicators", {})

        analyses = []
        for symbol in symbols:
            analysis = self._analyze_technicals(symbol, quotes.get(symbol, {}), indicators.get(symbol, {}))
            analyses.append(analysis)

        decision_content = {
            "action": "technical_analysis",
            "analyses": analyses,
            "signals": [a for a in analyses if a["signal"] != "neutral"],
        }

        return await self.log_decision(
            decision_type="research",
            decision=decision_content,
            rationale=f"Technical analysis on {len(symbols)} symbols",
            confidence=0.70,
        )

    async def vote(self, decision: AgentDecision, context: Dict) -> Vote:
        vote_type = self._evaluate_technical_signal(decision, context)
        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"Technical signal: {vote_type.value}",
            timestamp=None,
        )

    def _analyze_technicals(self, symbol: str, quote: Dict, indicators: Dict) -> Dict:
        """Analyze technical indicators."""
        rsi = indicators.get("rsi", 50)
        macd = indicators.get("macd", {})
        sma_20 = indicators.get("sma_20", 0)
        sma_50 = indicators.get("sma_50", 0)
        sma_200 = indicators.get("sma_200", 0)
        current_price = quote.get("last", 0)
        volume = quote.get("volume", 0)
        avg_volume = indicators.get("avg_volume", volume)

        score = 0
        reasons = []

        # RSI
        if rsi < 30:
            score += 2
            reasons.append("RSI oversold")
        elif rsi > 70:
            score -= 2
            reasons.append("RSI overbought")

        # MACD
        if macd.get("signal") == "bullish":
            score += 1
            reasons.append("MACD bullish")
        elif macd.get("signal") == "bearish":
            score -= 1
            reasons.append("MACD bearish")

        # Moving averages
        if current_price > sma_20 > sma_50 > sma_200:
            score += 2
            reasons.append("Strong uptrend")
        elif current_price < sma_20 < sma_50 < sma_200:
            score -= 2
            reasons.append("Strong downtrend")

        # Volume
        if volume > avg_volume * 1.5:
            score += 1
            reasons.append("High volume")

        signal = "buy" if score >= 2 else "sell" if score <= -2 else "neutral"

        return {
            "symbol": symbol,
            "score": score,
            "signal": signal,
            "indicators": {
                "rsi": rsi,
                "macd": macd.get("signal", "neutral"),
                "trend": "up" if current_price > sma_200 else "down",
            },
            "reasons": reasons,
        }

    def _evaluate_technical_signal(self, decision: AgentDecision, context: Dict) -> VoteType:
        import json
        content = json.loads(decision.decision)
        if decision.decision_type == "trade":
            # Check if technical signal aligns
            return VoteType.APPROVE
        return VoteType.ABSTAIN


class MacroAnalystAgent(ResearchAnalystBase):
    """Macro Analyst - Economic indicators, policy, themes."""

    def __init__(
        self,
        agent_id: str = "macro_analyst",
        name: str = "Macro Analyst",
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.MACRO_ANALYST,
            config=config,
            db_session=db_session,
        )

    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        macro_data = context.get("macro_indicators", {})
        policy_events = context.get("policy_events", [])

        analysis = self._analyze_macro(macro_data, policy_events)

        decision_content = {
            "action": "macro_analysis",
            "regime": analysis["regime"],
            "key_themes": analysis["themes"],
            "policy_outlook": analysis["policy"],
            "sector_implications": analysis["sectors"],
            "risk_factors": analysis["risks"],
        }

        return await self.log_decision(
            decision_type="research",
            decision=decision_content,
            rationale=f"Macro regime: {analysis['regime']}, themes: {len(analysis['themes'])}",
            confidence=0.80,
        )

    async def vote(self, decision: AgentDecision, context: Dict) -> Vote:
        vote_type = self._evaluate_macro_alignment(decision, context)
        return Vote(
            voter_id=self.agent_id,
            voter_role=self.role,
            vote=vote_type,
            weight=self.voting_weight,
            rationale=f"Macro alignment: {vote_type.value}",
            timestamp=None,
        )

    def _analyze_macro(self, macro_data: Dict, policy_events: List) -> Dict:
        """Analyze macroeconomic environment."""
        # Simplified regime detection
        gdp_growth = macro_data.get("gdp_growth", 0.06)
        inflation = macro_data.get("inflation", 0.05)
        repo_rate = macro_data.get("repo_rate", 0.065)
        unemployment = macro_data.get("unemployment", 0.07)

        if gdp_growth > 0.07 and inflation < 0.04:
            regime = "goldilocks"
        elif inflation > 0.06:
            regime = "stagflation" if gdp_growth < 0.05 else "overheating"
        elif gdp_growth < 0.04:
            regime = "recessionary"
        else:
            regime = "expansion"

        themes = []
        if regime == "goldilocks":
            themes = ["equities_favored", "cyclicals", "small_caps"]
        elif "inflation" in regime or regime == "stagflation":
            themes = ["commodities", "value", "short_duration"]
        elif regime == "recessionary":
            themes = ["defensives", "quality", "long_duration"]

        return {
            "regime": regime,
            "themes": themes,
            "policy": "tightening" if inflation > 0.05 else "accommodative",
            "sectors": self._sector_implications(regime),
            "risks": ["policy_error", "geopolitical", "china_slowdown"],
        }

    def _sector_implications(self, regime: str) -> Dict[str, str]:
        """Map regime to sector views."""
        if regime == "goldilocks":
            return {"tech": "overweight", "consumer_discretionary": "overweight", "financials": "neutral"}
        elif regime in ["overheating", "stagflation"]:
            return {"energy": "overweight", "materials": "overweight", "utilities": "underweight"}
        elif regime == "recessionary":
            return {"healthcare": "overweight", "staples": "overweight", "tech": "underweight"}
        return {}

    def _evaluate_macro_alignment(self, decision: AgentDecision, context: Dict) -> VoteType:
        import json
        content = json.loads(decision.decision)
        if decision.decision_type == "trade":
            sector = content.get("sector")
            # Check sector alignment with macro view
            return VoteType.APPROVE
        return VoteType.ABSTAIN