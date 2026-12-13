"""API dependencies."""

from collections.abc import AsyncGenerator

from fastapi import Depends, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_admin_user, get_current_active_user
from app.core.auth import get_current_user as auth_get_current_user
from app.core.database import get_db as get_db_session
from app.services.agent_manager import AgentManager
from app.services.audit import AuditService
from app.services.config import ConfigService
from app.services.governance import GovernanceService
from app.services.market_data import MarketDataService
from app.services.portfolio import PortfolioService
from app.services.strategy import StrategyService
from app.services.trading import TradingService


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
    return {"skip": skip, "limit": min(limit, 200)}


# Rate Limiting
_limiter: Limiter | None = None


def get_limiter() -> Limiter:
    """Get or create rate limiter instance."""
    global _limiter
    if _limiter is None:
        _limiter = Limiter(key_func=get_remote_address)
    return _limiter


def rate_limit(request: Request, limit: str = "60/minute"):
    """Rate limit dependency."""
    limiter = get_limiter()
    return limiter.limit(limit)(lambda: None)


# Re-export auth dependencies
get_current_active_user = get_current_active_user  # noqa: PLW0127
get_admin_user = get_admin_user  # noqa: PLW0127


async def get_current_agent(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(auth_get_current_user),
):
    """Get current agent (maps user to agent)."""
    from app.core.auth import get_current_agent as auth_get_current_agent
    return await auth_get_current_agent(current_user=current_user, db=db)
