"""Market data API routes."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select

from app.api.dependencies import (
    get_current_active_user,
    get_market_data_service,
    get_pagination,
)
from app.models.market import MarketData, SignalStatus, SignalType
from app.schemas.market import (
    MacroEventResponse,
    MarketDataResponse,
    NewsResponse,
    QuoteResponse,
    SignalResponse,
    TechnicalIndicatorsResponse,
)

router = APIRouter(prefix="/market", tags=["market"])

# Rate limiter for market data endpoints
limiter = Limiter(key_func=get_remote_address)


# Market Data
@router.get("/data/{symbol}", response_model=QuoteResponse)
@limiter.limit("120/minute")
async def get_market_data(
    request: Request,
    symbol: str,
    provider: str | None = Query(None, description="Data provider (yahoo, nse, coingecko, binance, alpha_vantage)"),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get latest market data for a symbol."""
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Route: get_market_data called: symbol={symbol}, provider={provider}")
    data = await market_data_service.get_quote(symbol, provider=provider)
    if not data:
        raise HTTPException(status_code=404, detail="Market data not found")
    return QuoteResponse(
        symbol=data.symbol,
        price=data.price,
        bid=data.bid,
        ask=data.ask,
        bid_size=data.bid_size,
        ask_size=data.ask_size,
        volume=data.volume,
        change=data.change,
        change_pct=data.change_pct,
        high=data.high,
        low=data.low,
        timestamp=data.timestamp,
        provider=provider or "yahoo",
    )


@router.get("/data", response_model=list[MarketDataResponse])
@limiter.limit("60/minute")
async def list_market_data(
    request: Request,
    symbol: str | None = Query(None),
    exchange: str | None = Query(None),
    pagination: dict = Depends(get_pagination),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """List market data from database."""
    session = market_data_service.session
    stmt = select(MarketData)
    if symbol:
        stmt = stmt.where(MarketData.symbol == symbol)
    if exchange:
        stmt = stmt.where(MarketData.exchange == exchange)
    stmt = stmt.order_by(MarketData.timestamp.desc()).offset(pagination["skip"]).limit(pagination["limit"])
    result = await session.execute(stmt)
    data = result.scalars().all()
    return [
        MarketDataResponse(
            symbol=d.symbol,
            price=d.close_price,
            bid=None,
            ask=None,
            volume=d.volume,
            change=Decimal("0"),
            change_pct=Decimal("0"),
            high=d.high_price,
            low=d.low_price,
            timestamp=d.timestamp,
        )
        for d in data
    ]


@router.post("/data/refresh/{symbol}")
@limiter.limit("10/minute")
async def refresh_market_data(
    request: Request,
    symbol: str,
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Force refresh market data from providers."""
    data = await market_data_service.get_quote(symbol)
    if not data:
        raise HTTPException(status_code=404, detail="Could not fetch quote")
    return data


# Historical Data
@router.get("/history/{symbol}")
@limiter.limit("30/minute")
async def get_historical_data(
    request: Request,
    symbol: str,
    interval: str = Query("1d", pattern="^(1m|5m|15m|30m|1h|1d|1w|1M)$"),
    period: str = Query("1mo", pattern="^(1d|5d|1mo|3mo|6mo|1y|2y|5y|10y|max)$"),
    provider: str | None = Query(None, description="Data provider (yahoo, nse, coingecko, binance, alpha_vantage)"),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get historical price data."""
    # Parse period to date range
    period_days = {
        "1d": 1, "5d": 5, "1mo": 30, "3mo": 90,
        "6mo": 180, "1y": 365, "2y": 730, "5y": 1825, "10y": 3650, "max": 7300
    }
    days = period_days.get(period, 30)
    end = datetime.now(UTC)
    start = end - timedelta(days=days)

    data = await market_data_service.get_historical(symbol, start, end, interval, provider=provider)
    return {
        "symbol": symbol,
        "interval": interval,
        "period": period,
        "data": [
            {
                "timestamp": d.timestamp.isoformat(),
                "open": float(d.open_price),
                "high": float(d.high_price),
                "low": float(d.low_price),
                "close": float(d.close_price),
                "volume": d.volume,
            }
            for d in data
        ]
    }


# Technical Indicators
@router.get("/indicators/{symbol}", response_model=TechnicalIndicatorsResponse)
@limiter.limit("30/minute")
async def get_technical_indicators(
    request: Request,
    symbol: str,
    interval: str = Query("1d"),
    period: str = Query("3mo"),
    provider: str | None = Query(None, description="Data provider (yahoo, nse, coingecko, binance, alpha_vantage)"),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get technical indicators for a symbol."""
    period_days = {
        "1d": 1, "5d": 5, "1mo": 30, "3mo": 90,
        "6mo": 180, "1y": 365, "2y": 730, "5y": 1825, "10y": 3650, "max": 7300
    }
    days = period_days.get(period, 90)

    indicators = await market_data_service.calculate_technical_indicators(symbol, lookback_days=days, provider=provider)
    if not indicators:
        raise HTTPException(status_code=404, detail="Could not calculate indicators")

    # Build response matching TechnicalIndicatorsResponse schema
    return TechnicalIndicatorsResponse(
        symbol=symbol,
        timestamp=datetime.now(UTC),
        sma_20=indicators.get("sma_20"),
        sma_50=indicators.get("sma_50"),
        sma_200=indicators.get("sma_200"),
        ema_12=indicators.get("ema_12"),
        ema_26=indicators.get("ema_26"),
        rsi_14=indicators.get("rsi_14"),
        macd=indicators.get("macd"),
        macd_signal=indicators.get("macd_signal"),
        macd_histogram=indicators.get("macd_histogram"),
        bollinger_upper=indicators.get("bollinger_upper"),
        bollinger_lower=indicators.get("bollinger_lower"),
        bollinger_middle=indicators.get("bollinger_middle"),
        atr_14=indicators.get("atr_14"),
        stoch_k=indicators.get("stoch_k"),
        stoch_d=indicators.get("stoch_d"),
        williams_r=indicators.get("williams_r"),
        cci_20=indicators.get("cci_20"),
        adx_14=indicators.get("adx_14"),
    )


@router.get("/indicators/{symbol}/{indicator_name}")
@limiter.limit("30/minute")
async def get_specific_indicator(
    request: Request,
    symbol: str,
    indicator_name: str,
    interval: str = Query("1d"),
    period: str = Query("3mo"),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get a specific technical indicator."""
    period_days = {
        "1d": 1, "5d": 5, "1mo": 30, "3mo": 90,
        "6mo": 180, "1y": 365, "2y": 730, "5y": 1825, "10y": 3650, "max": 7300
    }
    days = period_days.get(period, 90)

    indicators = await market_data_service.calculate_technical_indicators(symbol, lookback_days=days)
    if not indicators or indicator_name not in indicators:
        raise HTTPException(status_code=404, detail=f"Indicator {indicator_name} not found")
    return {indicator_name: indicators[indicator_name]}


# Signals
@router.get("/signals", response_model=list[SignalResponse])
@limiter.limit("60/minute")
async def list_signals(
    request: Request,
    symbol: str | None = Query(None),
    signal_type: SignalType | None = Query(None),
    status: SignalStatus | None = Query(None),
    agent_id: int | None = Query(None),
    pagination: dict = Depends(get_pagination),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """List trading signals."""
    # This would query the database
    return []


@router.get("/signals/{signal_id}", response_model=SignalResponse)
@limiter.limit("60/minute")
async def get_signal(
    request: Request,
    signal_id: int,
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get signal by ID."""
    # Query database
    raise HTTPException(status_code=404, detail="Signal not found")


# News
@router.get("/news", response_model=list[NewsResponse])
@limiter.limit("30/minute")
async def list_news(
    request: Request,
    symbol: str | None = Query(None),
    source: str | None = Query(None),
    category: str | None = Query(None),
    pagination: dict = Depends(get_pagination),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """List news articles."""
    # News fetching would need to be implemented
    return []


@router.get("/news/{news_id}", response_model=NewsResponse)
@limiter.limit("60/minute")
async def get_news(
    request: Request,
    news_id: int,
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get news by ID."""
    raise HTTPException(status_code=404, detail="News not found")


# Macro Events
@router.get("/macro", response_model=list[MacroEventResponse])
@limiter.limit("30/minute")
async def list_macro_events(
    request: Request,
    country: str | None = Query(None),
    event_type: str | None = Query(None),
    importance: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    pagination: dict = Depends(get_pagination),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """List macroeconomic events."""
    # Query database
    return []


# Market Status
@router.get("/status")
@limiter.limit("60/minute")
async def get_market_status(
    request: Request,
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get current market status (open/closed/pre/post)."""
    from datetime import datetime

    import pytz

    from app.core.config import settings

    tz = pytz.timezone(settings.timezone)
    now = datetime.now(tz)
    current_time = now.time()

    pre_open = datetime.strptime(settings.market_pre_open_start, "%H:%M").time()
    market_open = datetime.strptime(settings.market_open, "%H:%M").time()
    market_close = datetime.strptime(settings.market_close, "%H:%M").time()
    post_close = datetime.strptime(settings.market_post_close, "%H:%M").time()

    if current_time < pre_open:
        status = "closed"
    elif current_time < market_open:
        status = "pre_open"
    elif current_time < market_close:
        status = "open"
    elif current_time < post_close:
        status = "post_close"
    else:
        status = "closed"

    return {
        "status": status,
        "current_time": now.isoformat(),
        "timezone": settings.timezone,
    }


@router.get("/hours")
@limiter.limit("60/minute")
async def get_market_hours(
    request: Request,
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get market trading hours."""
    from app.core.config import settings
    return {
        "pre_open": settings.market_pre_open_start,
        "open": settings.market_open,
        "close": settings.market_close,
        "post_close": settings.market_post_close,
        "timezone": settings.timezone,
    }


# Search
@router.get("/search")
@limiter.limit("30/minute")
async def search_symbols(
    request: Request,
    query: str = Query(..., min_length=1, max_length=50),
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Search for symbols."""
    results = await market_data_service.search_symbols(query)
    return {"query": query, "results": results}


# Watchlist (placeholder - would need database storage)
@router.get("/watchlist")
@limiter.limit("60/minute")
async def get_watchlist(
    request: Request,
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Get default watchlist."""
    # Default Indian market watchlist
    return {
        "symbols": ["RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK", "HINDUNILVR", "ITC", "SBIN", "BHARTIARTL", "KOTAKBANK"]
    }


@router.post("/watchlist")
@limiter.limit("10/minute")
async def update_watchlist(
    request: Request,
    symbols: list[str],
    market_data_service=Depends(get_market_data_service),
    current_user=Depends(get_current_active_user),
):
    """Update watchlist."""
    # Would save to database in production
    return {"symbols": symbols, "status": "updated"}
