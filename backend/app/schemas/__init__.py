"""Pydantic schemas for Investment Office API."""

from app.schemas.agent import (
    AgentCreate,
    AgentUpdate,
    AgentResponse,
    AgentOfficeCreate,
    AgentOfficeResponse,
    AgentDeskCreate,
    AgentDeskResponse,
    AgentPerformanceReview,
)
from app.schemas.portfolio import (
    PortfolioCreate,
    PortfolioUpdate,
    PortfolioResponse,
    PositionCreate,
    PositionUpdate,
    PositionResponse,
)
from app.schemas.trading import (
    OrderCreate,
    OrderUpdate,
    OrderResponse,
    TradeResponse,
    OrderAlgorithmCreate,
    OrderAlgorithmResponse,
    CostBreakdown,
    CostBreakdownResponse,
)
from app.schemas.market import (
    MarketDataResponse,
    SignalCreate,
    SignalUpdate,
    SignalResponse,
    NewsResponse,
    MacroEventResponse,
)
from app.schemas.governance import (
    VoteCreate,
    VoteResponse,
    DeliberationCreate,
    DeliberationUpdate,
    DeliberationResponse,
    PerformanceReviewResponse,
)
from app.schemas.audit import AuditLogResponse
from app.schemas.config import SystemConfigCreate, SystemConfigUpdate, SystemConfigResponse
from app.schemas.strategy import StrategyCreate, StrategyUpdate, StrategyResponse
from app.schemas.common import (
    PaginatedResponse,
    ErrorResponse,
    SuccessResponse,
    HealthCheckResponse,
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