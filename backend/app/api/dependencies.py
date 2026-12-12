"""API dependencies."""

from typing import AsyncGenerator
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db as get_db_session
from app.services.agent_manager import AgentManager
from app.services.portfolio import PortfolioService
from app.services.trading import TradingService
from app.services.market_data import MarketDataService
from app.services.governance import GovernanceService
from app.services.audit import AuditService
from app.services.config import ConfigService
from app.services.strategy import StrategyService


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session."""
    async with get_db_session() as session:
        yield session


def get_agent_manager(db: AsyncSession = Depends(get_db)) -> AgentManager:
    """Get agent manager service."""
    return AgentManager(db)


def get_portfolio_service(db: AsyncSession = Depends(get_db)) -> PortfolioService:
    """Get portfolio service."""
    return PortfolioService(db)


def get_trading_service(db: AsyncSession = Depends(get_db)) -> TradingService:
    """Get trading service."""
    return TradingService(db)


def get_market_data_service(db: AsyncSession = Depends(get_db)) -> MarketDataService:
    """Get market data service."""
    return MarketDataService(db)


def get_governance_service(db: AsyncSession = Depends(get_db)) -> GovernanceService:
    """Get governance service."""
    return GovernanceService(db)


def get_audit_service(db: AsyncSession = Depends(get_db)) -> AuditService:
    """Get audit service."""
    return AuditService(db)


def get_config_service(db: AsyncSession = Depends(get_db)) -> ConfigService:
    """Get config service."""
    return ConfigService(db)


def get_strategy_service(db: AsyncSession = Depends(get_db)) -> StrategyService:
    """Get strategy service."""
    return StrategyService(db)


# Pagination
def get_pagination(skip: int = 0, limit: int = 100) -> dict:
    """Get pagination parameters."""
    return {"skip": skip, "limit": min(limit, 1000)}


# Authentication placeholder - would integrate with actual auth system
async def get_current_user() -> dict:
    """Get current user (placeholder for auth)."""
    return {"user_id": "system", "role": "admin"}


async def get_current_agent(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get current agent (placeholder for agent-based auth)."""
    # In production, would map user to agent
    return None