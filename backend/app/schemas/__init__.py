"""Pydantic schemas for Investment Office API."""

from app.schemas.agent import (
    AgentCreate,
    AgentDeskCreate,
    AgentDeskResponse,
    AgentOfficeCreate,
    AgentOfficeResponse,
    AgentPerformanceReview,
    AgentResponse,
    AgentUpdate,
)
from app.schemas.audit import AuditLogResponse
from app.schemas.common import (
    ErrorResponse,
    HealthCheckResponse,
    PaginatedResponse,
    SuccessResponse,
)
from app.schemas.config import SystemConfigCreate, SystemConfigResponse, SystemConfigUpdate
from app.schemas.governance import (
    DeliberationCreate,
    DeliberationResponse,
    DeliberationUpdate,
    PerformanceReviewResponse,
    VoteCreate,
    VoteResponse,
)
from app.schemas.market import (
    MacroEventResponse,
    MarketDataResponse,
    NewsResponse,
    QuoteResponse,
    SignalCreate,
    SignalResponse,
    SignalUpdate,
)
from app.schemas.portfolio import (
    PortfolioCreate,
    PortfolioResponse,
    PortfolioUpdate,
    PositionCreate,
    PositionResponse,
    PositionUpdate,
)
from app.schemas.strategy import StrategyCreate, StrategyResponse, StrategyUpdate
from app.schemas.trading import (
    CostBreakdown,
    CostBreakdownResponse,
    OrderAlgorithmCreate,
    OrderAlgorithmResponse,
    OrderCreate,
    OrderResponse,
    OrderUpdate,
    TradeResponse,
)

__all__ = [
    # Agent
    "AgentCreate",
    "AgentUpdate",
    "AgentResponse",
    "AgentOfficeCreate",
    "AgentOfficeResponse",
    "AgentDeskCreate",
    "AgentDeskResponse",
    "AgentPerformanceReview",
    # Portfolio
    "PortfolioCreate",
    "PortfolioUpdate",
    "PortfolioResponse",
    "PositionCreate",
    "PositionUpdate",
    "PositionResponse",
    # Trading
    "OrderCreate",
    "OrderUpdate",
    "OrderResponse",
    "TradeResponse",
    "OrderAlgorithmCreate",
    "OrderAlgorithmResponse",
    "CostBreakdown",
    "CostBreakdownResponse",
    # Market
    "MarketDataResponse",
    "QuoteResponse",
    "SignalCreate",
    "SignalUpdate",
    "SignalResponse",
    "NewsResponse",
    "MacroEventResponse",
    # Governance
    "VoteCreate",
    "VoteResponse",
    "DeliberationCreate",
    "DeliberationUpdate",
    "DeliberationResponse",
    "PerformanceReviewResponse",
    # Audit
    "AuditLogResponse",
    # Config
    "SystemConfigCreate",
    "SystemConfigUpdate",
    "SystemConfigResponse",
    # Strategy
    "StrategyCreate",
    "StrategyUpdate",
    "StrategyResponse",
    # Common
    "PaginatedResponse",
    "ErrorResponse",
    "SuccessResponse",
    "HealthCheckResponse",
]
