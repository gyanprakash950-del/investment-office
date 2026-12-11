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
]