"""API routes for the Investment Office dashboard."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.data.repository import (
    PortfolioRepository,
    PositionRepository,
    OrderRepository,
    TradeRepository,
    QuoteRepository,
    SymbolRepository,
    AgentRepository,
)
from src.models.portfolio import PortfolioSnapshot
from src.models.position import Position, PositionStatus
from src.models.order import Order, OrderStatus
from src.models.trade import Trade
from src.models.quote import Quote, QuoteType
from src.models.symbol import Symbol
from src.models.agent import AgentDecision, AgentMessage, Agent
from src.models.research import ResearchReport
from src.models.news import NewsItem
from src.models.macro import MacroIndicator


router = APIRouter()


# Dependency for database session (placeholder - would use actual DI)
async def get_db() -> AsyncSession:
    """Get database session."""
    # This would be replaced with actual session dependency
    from sqlalchemy.ext.asyncio import create_async_session
    from src.config.settings import get_settings
    settings = get_settings()
    engine = create_async_session(settings.database.url)
    async with engine() as session:
        yield session


# Response models
class PortfolioResponse(BaseModel):
    portfolio_id: int
    total_value: float
    cash_balance: float
    invested_value: float
    cash_pct: float
    unrealized_pnl: float
    realized_pnl: float
    total_pnl: float
    total_pnl_pct: float
    position_count: int
    var_95: Optional[float] = None
    var_99: Optional[float] = None
    max_drawdown: Optional[float] = None
    sharpe_ratio: Optional[float] = None


class PositionResponse(BaseModel):
    id: int
    symbol: str
    name: str
    quantity: float
    avg_entry_price: float
    current_price: Optional[float]
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    realized_pnl: float
    sector: Optional[str] = None
    side: str
    days_held: Optional[int] = None


class OrderResponse(BaseModel):
    id: int
    symbol: str
    side: str
    order_type: str
    status: str
    quantity: float
    filled_quantity: float
    remaining_quantity: float
    limit_price: Optional[float]
    avg_fill_price: Optional[float]
    submitted_at: datetime
    filled_at: Optional[datetime]


class TradeResponse(BaseModel):
    id: int
    symbol: str
    side: str
    quantity: float
    price: float
    gross_value: float
    net_value: float
    total_costs: float
    executed_at: datetime


class AgentDecisionResponse(BaseModel):
    id: int
    agent_id: str
    agent_role: str
    decision_type: str
    decision: dict
    rationale: Optional[str]
    confidence: float
    status: str
    created_at: datetime


class NewsResponse(BaseModel):
    id: int
    title: str
    summary: Optional[str]
    source: str
    category: str
    sentiment: str
    published_at: datetime


class QuoteResponse(BaseModel):
    symbol: str
    last: Optional[float]
    change: Optional[float]
    change_pct: Optional[float]
    volume: Optional[int]
    timestamp: datetime


# Portfolio endpoints
@router.get("/portfolio", response_model=PortfolioResponse)
async def get_portfolio(portfolio_id: int = 1, db: AsyncSession = Depends(get_db)):
    """Get current portfolio summary."""
    repo = PortfolioRepository(db)
    snapshot = await repo.find_latest(portfolio_id)

    if not snapshot:
        # Return default portfolio
        return PortfolioResponse(
            portfolio_id=portfolio_id,
            total_value=1_000_000,
            cash_balance=1_000_000,
            invested_value=0,
            cash_pct=100,
            unrealized_pnl=0,
            realized_pnl=0,
            total_pnl=0,
            total_pnl_pct=0,
            position_count=0,
        )

    return PortfolioResponse(
        portfolio_id=snapshot.portfolio_id,
        total_value=float(snapshot.total_value),
        cash_balance=float(snapshot.cash_balance),
        invested_value=float(snapshot.invested_value),
        cash_pct=float(snapshot.cash_pct),
        unrealized_pnl=float(snapshot.unrealized_pnl),
        realized_pnl=float(snapshot.realized_pnl),
        total_pnl=float(snapshot.total_pnl),
        total_pnl_pct=float(snapshot.total_pnl_pct),
        position_count=snapshot.total_positions,
        var_95=float(snapshot.var_95) if snapshot.var_95 else None,
        var_99=float(snapshot.var_99) if snapshot.var_99 else None,
        max_drawdown=float(snapshot.max_drawdown) if snapshot.max_drawdown else None,
        sharpe_ratio=float(snapshot.sharpe_ratio) if snapshot.sharpe_ratio else None,
    )


@router.get("/portfolio/performance")
async def get_portfolio_performance(
    portfolio_id: int = 1,
    days: int = 30,
    db: AsyncSession = Depends(get_db),
):
    """Get portfolio performance metrics."""
    repo = PortfolioRepository(db)
    metrics = await repo.get_performance_metrics(portfolio_id, days)
    return metrics


@router.get("/portfolio/history")
async def get_portfolio_history(
    portfolio_id: int = 1,
    days: int = 90,
    db: AsyncSession = Depends(get_db),
):
    """Get portfolio snapshot history."""
    repo = PortfolioRepository(db)
    end_date = date.today()
    start_date = end_date - timedelta(days=days)

    snapshots = await repo.find_by_date_range(portfolio_id, start_date, end_date)

    return [
        {
            "date": snap.snapshot_date.isoformat(),
            "total_value": float(snap.total_value),
            "cash_balance": float(snap.cash_balance),
            "invested_value": float(snap.invested_value),
            "daily_pnl": float(snap.daily_pnl),
            "total_pnl": float(snap.total_pnl),
            "daily_return": float(snap.daily_return) if snap.daily_return else None,
        }
        for snap in snapshots
    ]


# Position endpoints
@router.get("/positions", response_model=List[PositionResponse])
async def get_positions(portfolio_id: int = 1, db: AsyncSession = Depends(get_db)):
    """Get all open positions."""
    repo = PositionRepository(db)
    positions = await repo.find_open_positions(portfolio_id)

    return [
        PositionResponse(
            id=pos.id,
            symbol=pos.symbol.symbol if pos.symbol else "Unknown",
            name=pos.symbol.name if pos.symbol else "Unknown",
            quantity=float(pos.quantity),
            avg_entry_price=float(pos.avg_entry_price),
            current_price=float(pos.current_price) if pos.current_price else None,
            market_value=float(pos.quantity * (pos.current_price or pos.avg_entry_price)),
            unrealized_pnl=float(pos.unrealized_pnl),
            unrealized_pnl_pct=float(
                (pos.unrealized_pnl / pos.total_cost * 100) if pos.total_cost > 0 else 0
            ),
            realized_pnl=float(pos.realized_pnl),
            sector=pos.symbol.sector if pos.symbol else None,
            side=pos.side.value,
            days_held=(
                (datetime.utcnow().date() - pos.opened_at.date()).days
                if pos.opened_at else None
            ),
        )
        for pos in positions
    ]


# Order endpoints
@router.get("/orders", response_model=List[OrderResponse])
async def get_orders(
    portfolio_id: int = 1,
    status: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Get orders."""
    repo = OrderRepository(db)
    orders = await repo.find_pending(portfolio_id)

    # Filter by status if provided
    if status:
        orders = [o for o in orders if o.status.value == status]

    return [
        OrderResponse(
            id=o.id,
            symbol=o.symbol.symbol if o.symbol else "Unknown",
            side=o.side.value,
            order_type=o.order_type.value,
            status=o.status.value,
            quantity=float(o.quantity),
            filled_quantity=float(o.filled_quantity),
            remaining_quantity=float(o.remaining_quantity),
            limit_price=float(o.limit_price) if o.limit_price else None,
            avg_fill_price=float(o.avg_fill_price) if o.avg_fill_price else None,
            submitted_at=o.submitted_at,
            filled_at=o.filled_at,
        )
        for o in orders[:limit]
    ]


# Trade endpoints
@router.get("/trades", response_model=List[TradeResponse])
async def get_trades(
    portfolio_id: int = 1,
    days: int = 30,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """Get trade history."""
    repo = TradeRepository(db)
    end = datetime.utcnow()
    start = end - timedelta(days=days)

    trades = await repo.find_by_portfolio_date_range(portfolio_id, start, end)

    return [
        TradeResponse(
            id=t.id,
            symbol=t.symbol.symbol if t.symbol else "Unknown",
            side=t.side.value,
            quantity=float(t.quantity),
            price=float(t.price),
            gross_value=float(t.gross_value),
            net_value=float(t.net_value),
            total_costs=float(t.total_costs),
            executed_at=t.executed_at,
        )
        for t in trades[:limit]
    ]


# Agent endpoints
@router.get("/agents/decisions", response_model=List[AgentDecisionResponse])
async def get_agent_decisions(
    agent_id: Optional[str] = None,
    decision_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Get agent decisions."""
    query = select(AgentDecision).order_by(desc(AgentDecision.created_at))

    if agent_id:
        query = query.where(AgentDecision.agent_id == agent_id)
    if decision_type:
        query = query.where(AgentDecision.decision_type == decision_type)
    if status:
        from src.models.agent import DecisionStatus
        query = query.where(AgentDecision.status == DecisionStatus(status))

    query = query.limit(limit)
    result = await db.execute(query)
    decisions = result.scalars().all()

    import json
    return [
        AgentDecisionResponse(
            id=d.id,
            agent_id=d.agent_id,
            agent_role=d.agent_role.value,
            decision_type=d.decision_type,
            decision=json.loads(d.decision),
            rationale=d.rationale,
            confidence=d.confidence,
            status=d.status.value,
            created_at=d.created_at,
        )
        for d in decisions
    ]


@router.get("/agents/messages")
async def get_agent_messages(
    recipient_id: Optional[str] = None,
    unread_only: bool = False,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Get inter-agent messages."""
    query = select(AgentMessage).order_by(desc(AgentMessage.created_at))

    if recipient_id:
        query = query.where(AgentMessage.recipient_id == recipient_id)
    if unread_only:
        query = query.where(AgentMessage.read_at.is_(None))

    query = query.limit(limit)
    result = await db.execute(query)
    messages = result.scalars().all()

    import json
    return [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "sender_role": m.sender_role.value,
            "recipient_id": m.recipient_id,
            "message_type": m.message_type.value,
            "content": json.loads(m.content),
            "priority": m.priority,
            "read": m.read_at is not None,
            "created_at": m.created_at.isoformat(),
        }
        for m in messages
    ]


# Research endpoints
@router.get("/research/reports")
async def get_research_reports(
    symbol: Optional[str] = None,
    rating: Optional[str] = None,
    published_only: bool = True,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """Get research reports."""
    query = select(ResearchReport).order_by(desc(ResearchReport.created_at))

    if published_only:
        query = query.where(ResearchReport.is_published == True)
    if rating:
        from src.models.research import Rating
        query = query.where(ResearchReport.rating == Rating(rating))

    query = query.limit(limit)
    result = await db.execute(query)
    reports = result.scalars().all()

    import json
    return [
        {
            "id": r.id,
            "title": r.title,
            "summary": r.summary,
            "report_type": r.report_type.value,
            "rating": r.rating.value,
            "target_price": r.target_price,
            "current_price": r.current_price,
            "upside_pct": r.upside_pct,
            "author_id": r.author_id,
            "published_at": r.published_at.isoformat() if r.published_at else None,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]


# Market data endpoints
@router.get("/market/quotes", response_model=List[QuoteResponse])
async def get_market_quotes(
    symbols: Optional[str] = Query(None, description="Comma-separated symbols"),
    db: AsyncSession = Depends(get_db),
):
    """Get latest quotes."""
    quote_repo = QuoteRepository(db)
    symbol_repo = SymbolRepository(db)

    if symbols:
        symbol_list = [s.strip().upper() for s in symbols.split(",")]
        # Find symbol IDs
        symbol_ids = []
        for sym in symbol_list:
            # Try to find by symbol
            sym_obj = await symbol_repo.find_by_symbol_exchange(sym, "NSE")
            if sym_obj:
                symbol_ids.append(sym_obj.id)

        if symbol_ids:
            quotes = await quote_repo.find_latest_for_symbols(symbol_ids)
            return [
                QuoteResponse(
                    symbol=v.symbol.symbol if v.symbol else "Unknown",
                    last=float(v.last) if v.last else None,
                    change=float(v.change) if v.change else None,
                    change_pct=float(v.change_pct) if v.change_pct else None,
                    volume=v.volume,
                    timestamp=v.timestamp,
                )
                for v in quotes.values()
            ]

    return []


@router.get("/market/news", response_model=List[NewsResponse])
async def get_market_news(
    category: Optional[str] = None,
    sentiment: Optional[str] = None,
    hours: int = 24,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Get financial news."""
    from src.models.news import NewsCategory, NewsSentiment

    query = select(NewsItem).where(
        NewsItem.published_at >= datetime.utcnow() - timedelta(hours=hours)
    ).order_by(desc(NewsItem.published_at))

    if category:
        query = query.where(NewsItem.category == NewsCategory(category))
    if sentiment:
        query = query.where(NewsItem.sentiment == NewsSentiment(sentiment))

    query = query.limit(limit)
    result = await db.execute(query)
    news = result.scalars().all()

    return [
        NewsResponse(
            id=n.id,
            title=n.title,
            summary=n.summary,
            source=n.source,
            category=n.category.value,
            sentiment=n.sentiment.value,
            published_at=n.published_at,
        )
        for n in news
    ]


@router.get("/market/macro")
async def get_macro_indicators(
    category: Optional[str] = None,
    country: str = "IN",
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Get macroeconomic indicators."""
    from src.models.macro import MacroCategory

    query = select(MacroIndicator).where(
        MacroIndicator.country == country
    ).order_by(desc(MacroIndicator.period_end))

    if category:
        query = query.where(MacroIndicator.category == MacroCategory(category))

    query = query.limit(limit)
    result = await db.execute(query)
    indicators = result.scalars().all()

    return [
        {
            "id": i.id,
            "name": i.name,
            "code": i.code,
            "category": i.category.value,
            "value": float(i.value),
            "previous_value": float(i.previous_value) if i.previous_value else None,
            "change_pct": float(i.change_pct) if i.change_pct else None,
            "period_end": i.period_end.isoformat(),
            "source": i.source,
        }
        for i in indicators
    ]


# Agent management
@router.get("/agents")
async def get_agents(db: AsyncSession = Depends(get_db)):
    """Get all agents."""
    repo = AgentRepository(db)
    agents = await repo.find_active()

    return [
        {
            "agent_id": a.agent_id,
            "name": a.name,
            "role": a.role.value,
            "hierarchy_level": a.hierarchy_level,
            "voting_weight": a.voting_weight,
            "veto_power": a.veto_power,
            "supervisor_id": a.supervisor_id,
            "is_active": a.is_active,
        }
        for a in agents
    ]