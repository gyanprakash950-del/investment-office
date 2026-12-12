"""Market data API routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_market_data_service, get_pagination
from app.schemas.market import (
    MarketDataResponse, SignalResponse, NewsResponse, MacroEventResponse,
    TechnicalIndicatorsResponse,
)
from app.models.market import SignalType, SignalStatus

router = APIRouter(prefix="/market", tags=["market"])


# Market Data
@router.get("/data/{symbol}", response_model=MarketDataResponse)
async def get_market_data(
    symbol: str,
    market_data_service=Depends(get_market_data_service),
):
    """Get latest market data for a symbol."""
    data = await market_data_service.get_latest_quote(symbol)
    if not data:
        raise HTTPException(status_code=404, detail="Market data not found")
    return data


@router.get("/data", response_model=List[MarketDataResponse])
async def list_market_data(
    symbol: Optional[str] = Query(None),
    exchange: Optional[str] = Query(None),
    pagination: dict = Depends(get_pagination),
    market_data_service=Depends(get_market_data_service),
):
    """List market data."""
    # This would query the database for stored market data
    return []


@router.post("/data/refresh/{symbol}")
async def refresh_market_data(
    symbol: str,
    market_data_service=Depends(get_market_data_service),
):
    """Force refresh market data from providers."""
    data = await market_data_service.fetch_quote(symbol)
    return data


# Historical Data
@router.get("/history/{symbol}")
async def get_historical_data(
    symbol: str,
    interval: str = Query("1d", pattern="^(1m|5m|15m|30m|1h|1d|1w|1M)$"),
    period: str = Query("1mo", pattern="^(1d|5d|1mo|3mo|6mo|1y|2y|5y|10y|max)$"),
    market_data_service=Depends(get_market_data_service),
):
    """Get historical price data."""
    data = await market_data_service.get_historical_data(symbol, interval, period)
    return {"symbol": symbol, "interval": interval, "period": period, "data": data}


# Technical Indicators
@router.get("/indicators/{symbol}", response_model=TechnicalIndicatorsResponse)
async def get_technical_indicators(
    symbol: str,
    interval: str = Query("1d"),
    period: str = Query("3mo"),
    market_data_service=Depends(get_market_data_service),
):
    """Get technical indicators for a symbol."""
    indicators = await market_data_service.calculate_indicators(symbol, interval, period)
    if not indicators:
        raise HTTPException(status_code=404, detail="Could not calculate indicators")
    return indicators


@router.get("/indicators/{symbol}/{indicator_name}")
async def get_specific_indicator(
    symbol: str,
    indicator_name: str,
    interval: str = Query("1d"),
    period: str = Query("3mo"),
    market_data_service=Depends(get_market_data_service),
):
    """Get a specific technical indicator."""
    indicators = await market_data_service.calculate_indicators(symbol, interval, period)
    if not indicators or indicator_name not in indicators.__dict__:
        raise HTTPException(status_code=404, detail=f"Indicator {indicator_name} not found")
    return {indicator_name: getattr(indicators, indicator_name)}


# Signals
@router.get("/signals", response_model=List[SignalResponse])
async def list_signals(
    symbol: Optional[str] = Query(None),
    signal_type: Optional[SignalType] = Query(None),
    status: Optional[SignalStatus] = Query(None),
    agent_id: Optional[int] = Query(None),
    pagination: dict = Depends(get_pagination),
    market_data_service=Depends(get_market_data_service),
):
    """List trading signals."""
    # This would query the database
    return []


@router.get("/signals/{signal_id}", response_model=SignalResponse)
async def get_signal(
    signal_id: int,
    market_data_service=Depends(get_market_data_service),
):
    """Get signal by ID."""
    # Query database
    raise HTTPException(status_code=404, detail="Signal not found")


# News
@router.get("/news", response_model=List[NewsResponse])
async def list_news(
    symbol: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    pagination: dict = Depends(get_pagination),
    market_data_service=Depends(get_market_data_service),
):
    """List news articles."""
    news = await market_data_service.get_news(symbol, category, pagination["limit"])
    return news


@router.get("/news/{news_id}", response_model=NewsResponse)
async def get_news(
    news_id: int,
    market_data_service=Depends(get_market_data_service),
):
    """Get news by ID."""
    raise HTTPException(status_code=404, detail="News not found")


# Macro Events
@router.get("/macro", response_model=List[MacroEventResponse])
async def list_macro_events(
    country: Optional[str] = Query(None),
    event_type: Optional[str] = Query(None),
    importance: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    pagination: dict = Depends(get_pagination),
    market_data_service=Depends(get_market_data_service),
):
    """List macroeconomic events."""
    # Query database
    return []


# Market Status
@router.get("/status")
async def get_market_status(
    market_data_service=Depends(get_market_data_service),
):
    """Get current market status (open/closed/pre/post)."""
    return await market_data_service.get_market_status()


@router.get("/hours")
async def get_market_hours(
    market_data_service=Depends(get_market_data_service),
):
    """Get market trading hours."""
    return await market_data_service.get_market_hours()


# Search
@router.get("/search")
async def search_symbols(
    query: str = Query(..., min_length=1),
    market_data_service=Depends(get_market_data_service),
):
    """Search for symbols."""
    results = await market_data_service.search_symbols(query)
    return {"query": query, "results": results}


# Watchlist
@router.get("/watchlist")
async def get_watchlist(
    market_data_service=Depends(get_market_data_service),
):
    """Get default watchlist."""
    return await market_data_service.get_watchlist()


@router.post("/watchlist")
async def update_watchlist(
    symbols: List[str],
    market_data_service=Depends(get_market_data_service),
):
    """Update watchlist."""
    return await market_data_service.set_watchlist(symbols)