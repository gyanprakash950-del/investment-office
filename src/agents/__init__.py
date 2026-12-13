"""Agent package for the Investment Office system."""

from agents.base import BaseAgent, AgentConfig, Vote, Message, VoteType, DecisionStatus
from agents.ceo import CEOAgent
from agents.cfo import CFOAgent
from agents.cto import CTOAgent
from agents.risk import RiskOfficerAgent
from agents.compliance import ComplianceOfficerAgent
from agents.head_of_research import HeadOfResearchAgent
from agents.research import (
    FundamentalAnalystAgent,
    TechnicalAnalystAgent,
    MacroAnalystAgent,
)
from agents.trader import (
    HeadOfTradingAgent,
    ExecutionTraderAgent,
    PortfolioManagerAgent,
)

# Agent registry for factory pattern
AGENT_REGISTRY = {
    "ceo": CEOAgent,
    "cfo": CFOAgent,
    "cto": CTOAgent,
    "risk_officer": RiskOfficerAgent,
    "compliance_officer": ComplianceOfficerAgent,
    "head_of_research": HeadOfResearchAgent,
    "fundamental_analyst": FundamentalAnalystAgent,
    "technical_analyst": TechnicalAnalystAgent,
    "macro_analyst": MacroAnalystAgent,
    "head_of_trading": HeadOfTradingAgent,
    "execution_trader": ExecutionTraderAgent,
    "portfolio_manager": PortfolioManagerAgent,
}


def create_agent(agent_id: str) -> BaseAgent | None:
    """Create an agent instance by ID using the registry."""
    agent_class = AGENT_REGISTRY.get(agent_id)
    if agent_class:
        return agent_class()
    return None


__all__ = [
    "BaseAgent",
    "AgentConfig",
    "Vote",
    "Message",
    "VoteType",
    "DecisionStatus",
    "CEOAgent",
    "CFOAgent",
    "RiskOfficerAgent",
    "ComplianceOfficerAgent",
    "FundamentalAnalystAgent",
    "TechnicalAnalystAgent",
    "MacroAnalystAgent",
    "HeadOfTradingAgent",
    "ExecutionTraderAgent",
    "PortfolioManagerAgent",
    "AGENT_REGISTRY",
    "create_agent",
]