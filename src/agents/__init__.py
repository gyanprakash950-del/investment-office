"""Agent package for the Investment Office system."""

from src.agents.base import BaseAgent, AgentConfig, Vote, Message, VoteType, DecisionStatus
from src.agents.ceo import CEOAgent
from src.agents.cfo import CFOAgent
from src.agents.risk import RiskOfficerAgent
from src.agents.compliance import ComplianceOfficerAgent
from src.agents.research import (
    FundamentalAnalystAgent,
    TechnicalAnalystAgent,
    MacroAnalystAgent,
)
from src.agents.trader import (
    HeadOfTradingAgent,
    ExecutionTraderAgent,
    PortfolioManagerAgent,
)

# Agent registry for factory pattern
AGENT_REGISTRY = {
    "ceo": CEOAgent,
    "cfo": CFOAgent,
    "risk_officer": RiskOfficerAgent,
    "compliance_officer": ComplianceOfficerAgent,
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