"""Market data service for fetching and caching market data."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import httpx
import pandas as pd
import yfinance as yf
from asyncio_throttle import Throttler
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.models.market import MarketData

logger = logging.getLogger(__name__)


@dataclass
class QuoteData:
    """Real-time quote data."""
    symbol: str
    price: float
    bid: float
    ask: float
    bid_size: int
    ask_size: int
    volume: int
    change: float
    change_pct: float
    high: float
    low: float
    timestamp: datetime


class DataProvider(ABC):
    """Abstract base class for data providers."""

    @abstractmethod
    async def get_quote(self, symbol: str) -> QuoteData | None:
        """Get real-time quote for a symbol."""
        pass

    @abstractmethod
    async def get_historical(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
    ) -> list[MarketData]:
        """Get historical data for a symbol."""
        pass

    @abstractmethod
    async def search_symbols(self, query: str) -> list[dict[str, Any]]:
        """Search for symbols."""
        pass


class YahooProvider(DataProvider):
    """Yahoo Finance data provider."""

    def __init__(self, throttler: Throttler):
        self.throttler = throttler
        self.cache: dict[str, tuple[QuoteData, datetime]] = {}
        self.cache_duration = timedelta(seconds=settings.cache_duration_seconds)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def get_quote(self, symbol: str) -> QuoteData | None:
        """Get real-time quote from Yahoo Finance."""
        async with self.throttler:
            # Check cache
            if symbol in self.cache:
                cached_data, cached_time = self.cache[symbol]
                if datetime.now(UTC) - cached_time < self.cache_duration:
                    return cached_data

            try:
                # Use yfinance for quote
                ticker = yf.Ticker(f"{symbol}.NS" if not symbol.endswith(".NS") else symbol)
                info = ticker.info

                if not info or "regularMarketPrice" not in info:
                    logger.warning(f"No quote data for {symbol}")
                    return None

                quote = QuoteData(
                    symbol=symbol,
                    price=info.get("regularMarketPrice", 0),
                    bid=info.get("bid", 0),
                    ask=info.get("ask", 0),
                    bid_size=info.get("bidSize", 0),
                    ask_size=info.get("askSize", 0),
                    volume=info.get("regularMarketVolume", 0),
                    change=info.get("regularMarketChange", 0),
                    change_pct=info.get("regularMarketChangePercent", 0),
                    high=info.get("regularMarketDayHigh", 0),
                    low=info.get("regularMarketDayLow", 0),
                    timestamp=datetime.now(UTC),
                )

                self.cache[symbol] = (quote, datetime.now(UTC))
                return quote

            except Exception as e:
                logger.error(f"Error fetching quote for {symbol}: {e}")
                return None

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def get_historical(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
    ) -> list[MarketData]:
        """Get historical data from Yahoo Finance."""
        async with self.throttler:
            try:
                ticker = yf.Ticker(f"{symbol}.NS" if not symbol.endswith(".NS") else symbol)
                df = ticker.history(start=start, end=end, interval=interval)

                if df.empty:
                    return []

                market_data_list = []
                for idx, row in df.iterrows():
                    ts = idx.to_pydatetime() if hasattr(idx, "to_pydatetime") else idx
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=UTC)
                    md = MarketData(
                        symbol=symbol,
                        exchange="NSE",
                        timestamp=ts,
                        open_price=Decimal(str(row["Open"])),
                        high_price=Decimal(str(row["High"])),
                        low_price=Decimal(str(row["Low"])),
                        close_price=Decimal(str(row["Close"])),
                        volume=int(row["Volume"]),
                        vwap=Decimal(str((row["High"] + row["Low"] + row["Close"]) / 3)),
                        interval=interval,
                        source="yahoo",
                        is_adjusted=True,
                    )
                    market_data_list.append(md)

                return market_data_list

            except Exception as e:
                logger.error(f"Error fetching historical for {symbol}: {e}")
                return []

    async def search_symbols(self, query: str) -> list[dict[str, Any]]:
        """Search symbols using Yahoo Finance."""
        async with self.throttler:
            try:
                # Simple search - in production use a proper search API
                ticker = yf.Ticker(query.upper())
                info = ticker.info
                if info and "symbol" in info:
                    return [{
                        "symbol": info["symbol"],
                        "name": info.get("longName", info.get("shortName", "")),
                        "exchange": "NSE",
                        "type": "equity",
                    }]
                return []
            except Exception:
                return []


class NSEProvider(DataProvider):
    """NSE India data provider (using public APIs)."""

    def __init__(self, throttler: Throttler):
        self.throttler = throttler
        self.base_url = "https://www.nseindia.com/api"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        }
        self.client = httpx.AsyncClient(headers=self.headers, timeout=30.0)
        self.cache: dict[str, tuple[QuoteData, datetime]] = {}
        self.cache_duration = timedelta(seconds=settings.cache_duration_seconds)

    async def close(self):
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def get_quote(self, symbol: str) -> QuoteData | None:
        """Get real-time quote from NSE."""
        async with self.throttler:
            if symbol in self.cache:
                cached_data, cached_time = self.cache[symbol]
                if datetime.now(UTC) - cached_time < self.cache_duration:
                    return cached_data

            try:
                # NSE quote API
                url = f"{self.base_url}/quote-equity?symbol={symbol.upper()}"
                response = await self.client.get(url)
                response.raise_for_status()
                data = response.json()

                price_info = data.get("priceInfo", {})
                quote = QuoteData(
                    symbol=symbol,
                    price=price_info.get("lastPrice", 0),
                    bid=price_info.get("bidPrice1", 0) or 0,
                    ask=price_info.get("askPrice1", 0) or 0,
                    bid_size=price_info.get("bidQty1", 0) or 0,
                    ask_size=price_info.get("askQty1", 0) or 0,
                    volume=data.get("securityInfo", {}).get("totalTradedVolume", 0),
                    change=price_info.get("change", 0),
                    change_pct=price_info.get("pChange", 0),
                    high=price_info.get("intraDayHighLow", {}).get("max", 0),
                    low=price_info.get("intraDayHighLow", {}).get("min", 0),
                    timestamp=datetime.now(UTC),
                )

                self.cache[symbol] = (quote, datetime.now(UTC))
                return quote

            except Exception as e:
                logger.error(f"Error fetching NSE quote for {symbol}: {e}")
                return None

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def get_historical(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
    ) -> list[MarketData]:
        """Get historical data from NSE."""
        async with self.throttler:
            try:
                # NSE historical API
                from_date = start.strftime("%d-%m-%Y")
                to_date = end.strftime("%d-%m-%Y")
                url = f"{self.base_url}/historical/cm/equity?symbol={symbol.upper()}&from={from_date}&to={to_date}"

                response = await self.client.get(url)
                response.raise_for_status()
                data = response.json()

                market_data_list = []
                for item in data.get("data", []):
                    ts = datetime.strptime(item["CH_TIMESTAMP"], "%d-%b-%Y")
                    ts = ts.replace(tzinfo=UTC)
                    md = MarketData(
                        symbol=symbol,
                        exchange="NSE",
                        timestamp=ts,
                        open_price=Decimal(str(item["CH_OPENING_PRICE"])),
                        high_price=Decimal(str(item["CH_TRADE_HIGH_PRICE"])),
                        low_price=Decimal(str(item["CH_TRADE_LOW_PRICE"])),
                        close_price=Decimal(str(item["CH_CLOSING_PRICE"])),
                        volume=int(item["CH_TOTAL_TRADED_QTY"]),
                        interval=interval,
                        source="nse",
                        is_adjusted=False,
                    )
                    market_data_list.append(md)

                return market_data_list

            except Exception as e:
                logger.error(f"Error fetching NSE historical for {symbol}: {e}")
                return []

    async def search_symbols(self, query: str) -> list[dict[str, Any]]:
        """Search symbols on NSE."""
        async with self.throttler:
            try:
                url = f"{self.base_url}/search/autocomplete?q={query}"
                response = await self.client.get(url)
                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("symbols", []):
                    results.append({
                        "symbol": item.get("symbol", ""),
                        "name": item.get("name", ""),
                        "exchange": "NSE",
                        "type": "equity",
                    })
                return results

            except Exception as e:
                logger.error(f"Error searching NSE symbols: {e}")
                return []


class AlphaVantageProvider(DataProvider):
    """Alpha Vantage data provider."""

    def __init__(self, throttler: Throttler, api_key: str):
        self.throttler = throttler
        self.api_key = api_key
        self.base_url = "https://www.alphavantage.co/query"
        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def get_quote(self, symbol: str) -> QuoteData | None:
        async with self.throttler:
            try:
                params = {
                    "function": "GLOBAL_QUOTE",
                    "symbol": f"{symbol}.BSE",  # Alpha Vantage uses BSE
                    "apikey": self.api_key,
                }
                response = await self.client.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()

                quote_data = data.get("Global Quote", {})
                if not quote_data:
                    return None

                return QuoteData(
                    symbol=symbol,
                    price=float(quote_data.get("05. price", 0)),
                    bid=0,
                    ask=0,
                    bid_size=0,
                    ask_size=0,
                    volume=int(quote_data.get("06. volume", 0)),
                    change=float(quote_data.get("09. change", 0)),
                    change_pct=float(quote_data.get("10. change percent", "0%").rstrip("%")),
                    high=float(quote_data.get("03. high", 0)),
                    low=float(quote_data.get("04. low", 0)),
                    timestamp=datetime.now(UTC),
                )

            except Exception as e:
                logger.error(f"Error fetching Alpha Vantage quote for {symbol}: {e}")
                return None

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def get_historical(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
    ) -> list[MarketData]:
        async with self.throttler:
            try:
                # Map interval
                av_interval = "daily"
                if interval in ["1m", "5m", "15m", "30m", "60m"]:
                    av_interval = "intraday"

                params = {
                    "function": "TIME_SERIES_DAILY_ADJUSTED" if av_interval == "daily" else "TIME_SERIES_INTRADAY",
                    "symbol": f"{symbol}.BSE",
                    "apikey": self.api_key,
                    "outputsize": "full",
                }
                if av_interval == "intraday":
                    params["interval"] = interval

                response = await self.client.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()

                time_series_key = [k for k in data.keys() if "Time Series" in k]
                if not time_series_key:
                    return []

                market_data_list = []
                for date_str, values in data[time_series_key[0]].items():
                    dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S" if av_interval == "intraday" else "%Y-%m-%d")
                    dt = dt.replace(tzinfo=UTC)
                    if dt < start or dt > end:
                        continue

                    md = MarketData(
                        symbol=symbol,
                        exchange="BSE",
                        timestamp=dt,
                        open_price=Decimal(str(values["1. open"])),
                        high_price=Decimal(str(values["2. high"])),
                        low_price=Decimal(str(values["3. low"])),
                        close_price=Decimal(str(values["4. close"])),
                        volume=int(values["6. volume"]),
                        interval=interval,
                        source="alpha_vantage",
                        is_adjusted=True,
                    )
                    market_data_list.append(md)

                return market_data_list

            except Exception as e:
                logger.error(f"Error fetching Alpha Vantage historical for {symbol}: {e}")
                return []

    async def search_symbols(self, query: str) -> list[dict[str, Any]]:
        async with self.throttler:
            try:
                params = {
                    "function": "SYMBOL_SEARCH",
                    "keywords": query,
                    "apikey": self.api_key,
                }
                response = await self.client.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("bestMatches", []):
                    results.append({
                        "symbol": item.get("1. symbol", "").replace(".BSE", ""),
                        "name": item.get("2. name", ""),
                        "exchange": "BSE",
                        "type": item.get("3. type", "equity"),
                    })
                return results

            except Exception as e:
                logger.error(f"Error searching Alpha Vantage symbols: {e}")
                return []


class CoinGeckoProvider(DataProvider):
    """CoinGecko free API for crypto data."""

    def __init__(self, throttler: Throttler):
        self.throttler = throttler
        self.base_url = "https://api.coingecko.com/api/v3"
        self.client = httpx.AsyncClient(timeout=30.0)
        self.cache: dict[str, tuple[QuoteData, datetime]] = {}
        self.cache_duration = timedelta(seconds=60)

    async def close(self):
        await self.client.aclose()

    async def _map_symbol(self, symbol: str) -> str:
        """Map trading symbol to CoinGecko ID."""
        symbol_map = {
            "BTC": "bitcoin", "ETH": "ethereum", "BNB": "binancecoin",
            "SOL": "solana", "ADA": "cardano", "XRP": "ripple",
            "DOGE": "dogecoin", "MATIC": "matic-network", "DOT": "polkadot",
            "AVAX": "avalanche-2", "LINK": "chainlink", "UNI": "uniswap",
            "ATOM": "cosmos", "NEAR": "near", "ARB": "arbitrum",
            "OP": "optimism", "APT": "aptos", "SUI": "sui",
            "INJ": "injective-protocol", "TIA": "celestia",
            "RENDER": "render-token", "FET": "fetch-ai",
            "WLD": "worldcoin-wld", "SEI": "sei-network",
        }
        return symbol_map.get(symbol.upper(), symbol.lower())

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def get_quote(self, symbol: str) -> QuoteData | None:
        async with self.throttler:
            if symbol in self.cache:
                cached_data, cached_time = self.cache[symbol]
                if datetime.now(UTC) - cached_time < self.cache_duration:
                    return cached_data

            try:
                coin_id = await self._map_symbol(symbol)
                params = {"ids": coin_id, "vs_currencies": "usd", "include_24hr_change": "true", "include_24hr_vol": "true", "include_last_updated_at": "true"}
                response = await self.client.get(f"{self.base_url}/simple/price", params=params)
                response.raise_for_status()
                data = response.json()

                if coin_id not in data:
                    return None

                coin_data = data[coin_id]
                price = coin_data.get("usd", 0)
                change_24h = coin_data.get("usd_24h_change", 0)
                volume_24h = coin_data.get("usd_24h_vol", 0)

                quote = QuoteData(symbol=symbol.upper(), price=price, bid=price, ask=price, bid_size=0, ask_size=0, volume=int(volume_24h), change=price * change_24h / 100, change_pct=change_24h, high=price, low=price, timestamp=datetime.now(UTC))
                self.cache[symbol] = (quote, datetime.now(UTC))
                return quote

            except Exception as e:
                logger.error(f"Error fetching CoinGecko quote for {symbol}: {e}")
                return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def get_historical(self, symbol: str, start: datetime, end: datetime, interval: str = "1d") -> list[MarketData]:
        async with self.throttler:
            try:
                coin_id = await self._map_symbol(symbol)
                days = (end - start).days
                days = min(days, 365)
                params = {"vs_currency": "usd", "days": str(days), "interval": "daily" if interval == "1d" else "hourly"}
                response = await self.client.get(f"{self.base_url}/coins/{coin_id}/market_chart", params=params)
                response.raise_for_status()
                data = response.json()

                market_data_list = []
                prices = data.get("prices", [])
                volumes = data.get("total_volumes", [])

                for i, (ts, price) in enumerate(prices):
                    dt = datetime.fromtimestamp(ts / 1000, tz=UTC)
                    if dt < start or dt > end: continue
                    volume = int(volumes[i][1]) if i < len(volumes) else 0
                    md = MarketData(symbol=symbol.upper(), exchange="COINGECKO", timestamp=dt, open_price=Decimal(str(price)), high_price=Decimal(str(price)), low_price=Decimal(str(price)), close_price=Decimal(str(price)), volume=volume, vwap=Decimal(str(price)), interval=interval, source="coingecko", is_adjusted=False)
                    market_data_list.append(md)
                return market_data_list

            except Exception as e:
                logger.error(f"Error fetching CoinGecko historical for {symbol}: {e}")
                return []

    async def search_symbols(self, query: str) -> list[dict[str, Any]]:
        async with self.throttler:
            try:
                response = await self.client.get(f"{self.base_url}/search", params={"query": query})
                response.raise_for_status()
                data = response.json()
                results = []
                for coin in data.get("coins", [])[:10]:
                    results.append({"symbol": coin.get("symbol", "").upper(), "name": coin.get("name", ""), "exchange": "COINGECKO", "type": "crypto"})
                return results
            except Exception as e:
                logger.error(f"Error searching CoinGecko symbols: {e}")
                return []


class BinanceProvider(DataProvider):
    """Binance public API for crypto data."""

    def __init__(self, throttler: Throttler):
        self.throttler = throttler
        self.base_url = "https://api.binance.com/api/v3"
        self.client = httpx.AsyncClient(timeout=30.0)
        self.cache: dict[str, tuple[QuoteData, datetime]] = {}
        self.cache_duration = timedelta(seconds=30)

    async def close(self):
        await self.client.aclose()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def get_quote(self, symbol: str) -> QuoteData | None:
        async with self.throttler:
            if symbol in self.cache:
                cached_data, cached_time = self.cache[symbol]
                if datetime.now(UTC) - cached_time < self.cache_duration:
                    return cached_data

            try:
                binance_symbol = f"{symbol.upper()}USDT"
                response = await self.client.get(f"{self.base_url}/ticker/24hr", params={"symbol": binance_symbol})
                response.raise_for_status()
                data = response.json()

                book_response = await self.client.get(f"{self.base_url}/depth", params={"symbol": binance_symbol, "limit": 5})
                book_response.raise_for_status()
                book_data = book_response.json()

                bid = float(book_data["bids"][0][0]) if book_data["bids"] else 0
                ask = float(book_data["asks"][0][0]) if book_data["asks"] else 0
                bid_size = float(book_data["bids"][0][1]) if book_data["bids"] else 0
                ask_size = float(book_data["asks"][0][1]) if book_data["asks"] else 0

                price = float(data["lastPrice"])
                change_24h = float(data["priceChangePercent"])
                volume_24h = float(data["volume"])

                quote = QuoteData(symbol=symbol.upper(), price=price, bid=bid, ask=ask, bid_size=int(bid_size), ask_size=int(ask_size), volume=int(volume_24h), change=price * change_24h / 100, change_pct=change_24h, high=float(data["highPrice"]), low=float(data["lowPrice"]), timestamp=datetime.now(UTC))
                self.cache[symbol] = (quote, datetime.now(UTC))
                return quote

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 400: logger.warning(f"Symbol {symbol} not found on Binance")
                else: logger.error(f"Error fetching Binance quote for {symbol}: {e}")
                return None
            except Exception as e:
                logger.error(f"Error fetching Binance quote for {symbol}: {e}")
                return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def get_historical(self, symbol: str, start: datetime, end: datetime, interval: str = "1d") -> list[MarketData]:
        async with self.throttler:
            try:
                binance_symbol = f"{symbol.upper()}USDT"
                interval_map = {"1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m", "1h": "1h", "4h": "4h", "1d": "1d", "1w": "1w", "1M": "1M"}
                binance_interval = interval_map.get(interval, "1d")
                params = {"symbol": binance_symbol, "interval": binance_interval, "startTime": int(start.timestamp() * 1000), "endTime": int(end.timestamp() * 1000), "limit": 1000}
                response = await self.client.get(f"{self.base_url}/klines", params=params)
                response.raise_for_status()
                data = response.json()

                market_data_list = []
                for kline in data:
                    md = MarketData(symbol=symbol.upper(), exchange="BINANCE", timestamp=datetime.fromtimestamp(kline[0] / 1000, tz=UTC), open_price=Decimal(str(kline[1])), high_price=Decimal(str(kline[2])), low_price=Decimal(str(kline[3])), close_price=Decimal(str(kline[4])), volume=int(float(kline[5])), vwap=Decimal(str((float(kline[2]) + float(kline[3]) + float(kline[4])) / 3)), interval=interval, source="binance", is_adjusted=False)
                    market_data_list.append(md)
                return market_data_list

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 400: logger.warning(f"Symbol {symbol} not found on Binance")
                else: logger.error(f"Error fetching Binance historical for {symbol}: {e}")
                return []
            except Exception as e:
                logger.error(f"Error fetching Binance historical for {symbol}: {e}")
                return []

    async def search_symbols(self, query: str) -> list[dict[str, Any]]:
        async with self.throttler:
            try:
                response = await self.client.get(f"{self.base_url}/exchangeInfo")
                response.raise_for_status()
                data = response.json()
                results = []
                query_upper = query.upper()
                for symbol_info in data.get("symbols", []):
                    if symbol_info.get("status") != "TRADING": continue
                    base_asset = symbol_info.get("baseAsset", "")
                    quote_asset = symbol_info.get("quoteAsset", "")
                    if quote_asset == "USDT" and (query_upper in base_asset or query_upper in symbol_info.get("symbol", "")):
                        results.append({"symbol": base_asset, "name": base_asset, "exchange": "BINANCE", "type": "crypto"})
                        if len(results) >= 10: break
                return results
            except Exception as e:
                logger.error(f"Error searching Binance symbols: {e}")
                return []


class MarketDataService:
    """Main market data service coordinating multiple providers."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.throttler = Throttler(rate_limit=settings.rate_limit_requests_per_second)

        # Initialize providers
        self.providers: dict[str, DataProvider] = {
            "yahoo": YahooProvider(self.throttler),
            "nse": NSEProvider(self.throttler),
            "coingecko": CoinGeckoProvider(self.throttler),
            "binance": BinanceProvider(self.throttler),
        }

        if settings.alpha_vantage_api_key:
            self.providers["alpha_vantage"] = AlphaVantageProvider(self.throttler, settings.alpha_vantage_api_key)

        self.primary_provider = self.providers.get(settings.primary_data_provider, self.providers["yahoo"])

    async def close(self):
        """Close all provider connections."""
        for provider in self.providers.values():
            if hasattr(provider, "close"):
                await provider.close()

    async def get_quote(self, symbol: str, provider: str | None = None) -> QuoteData | None:
        """Get real-time quote for a symbol."""
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"get_quote called: symbol={symbol}, provider={provider}, primary={settings.primary_data_provider}")
        logger.info(f"Available providers: {list(self.providers.keys())}")
        prov = self.providers.get(provider or settings.primary_data_provider, self.primary_provider)
        logger.info(f"Selected provider: {type(prov).__name__}")
        return await prov.get_quote(symbol)

    async def get_historical(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        interval: str = "1d",
        provider: str | None = None,
    ) -> list[MarketData]:
        """Get historical data for a symbol."""
        prov = self.providers.get(provider or settings.primary_data_provider, self.primary_provider)
        return await prov.get_historical(symbol, start, end, interval)

    async def search_symbols(self, query: str) -> list[dict[str, Any]]:
        """Search for symbols across providers."""
        # Try primary provider first
        results = await self.primary_provider.search_symbols(query)
        if results:
            return results

        # Fallback to other providers
        for name, provider in self.providers.items():
            if name != settings.primary_data_provider:
                results = await provider.search_symbols(query)
                if results:
                    return results
        return []

    async def save_market_data(self, market_data: list[MarketData]) -> int:
        """Save market data to database with upsert."""

        saved = 0
        for md in market_data:
            # Check if exists
            stmt = select(MarketData).where(
                and_(
                    MarketData.symbol == md.symbol,
                    MarketData.timestamp == md.timestamp,
                    MarketData.interval == md.interval,
                )
            )
            result = await self.session.execute(stmt)
            existing = result.scalar_one_or_none()

            if existing:
                # Update
                existing.open_price = md.open_price
                existing.high_price = md.high_price
                existing.low_price = md.low_price
                existing.close_price = md.close_price
                existing.volume = md.volume
                existing.vwap = md.vwap
                existing.updated_at = datetime.now(UTC)
            else:
                self.session.add(md)
                saved += 1

        await self.session.commit()
        return saved

    async def get_latest_price(self, symbol: str) -> Decimal | None:
        """Get latest price from database."""
        stmt = select(MarketData.close_price).where(
            MarketData.symbol == symbol
        ).order_by(MarketData.timestamp.desc()).limit(1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def calculate_technical_indicators(self, symbol: str, lookback_days: int = 200, provider: str | None = None) -> dict[str, float]:
        """Calculate technical indicators for a symbol."""
        end = datetime.now(UTC)
        start = end - timedelta(days=lookback_days)

        historical = await self.get_historical(symbol, start, end, "1d", provider=provider)
        if len(historical) < 20:
            return {}

        # Convert to DataFrame
        df = pd.DataFrame([{
            "timestamp": h.timestamp,
            "open": float(h.open_price),
            "high": float(h.high_price),
            "low": float(h.low_price),
            "close": float(h.close_price),
            "volume": h.volume,
        } for h in historical])

        df = df.sort_values("timestamp")
        close = df["close"]
        high = df["high"]
        low = df["low"]
        volume = df["volume"]

        indicators = {}

        # SMA
        indicators["sma_20"] = close.rolling(20).mean().iloc[-1] if len(close) >= 20 else None
        indicators["sma_50"] = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else None
        indicators["sma_200"] = close.rolling(200).mean().iloc[-1] if len(close) >= 200 else None

        # EMA
        indicators["ema_12"] = close.ewm(span=12, adjust=False).mean().iloc[-1]
        indicators["ema_26"] = close.ewm(span=26, adjust=False).mean().iloc[-1]

        # RSI
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        indicators["rsi_14"] = (100 - (100 / (1 + rs))).iloc[-1] if len(close) >= 14 else None

        # MACD
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        indicators["macd"] = macd.iloc[-1]
        indicators["macd_signal"] = signal.iloc[-1]
        indicators["macd_histogram"] = (macd - signal).iloc[-1]

        # Bollinger Bands
        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        indicators["bollinger_upper"] = (sma20 + 2 * std20).iloc[-1] if len(close) >= 20 else None
        indicators["bollinger_lower"] = (sma20 - 2 * std20).iloc[-1] if len(close) >= 20 else None
        indicators["bollinger_middle"] = sma20.iloc[-1] if len(close) >= 20 else None

        # ATR
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        indicators["atr_14"] = tr.rolling(14).mean().iloc[-1] if len(close) >= 14 else None

        # Clean None values
        return {k: v for k, v in indicators.items() if v is not None}

    async def update_market_data_job(self) -> dict[str, int]:
        """Background job to update market data for all tracked symbols."""
        from sqlalchemy import distinct, select

        from app.models.portfolio import Position

        # Get unique symbols from positions
        stmt = select(distinct(Position.symbol)).where(Position.quantity > 0)
        result = await self.session.execute(stmt)
        symbols = [row[0] for row in result.all()]

        # Add major indices
        symbols.extend(["NIFTY50", "BANKNIFTY", "SENSEX", "NIFTYIT", "NIFTYPHARMA"])

        # Add major crypto symbols
        crypto_symbols = ["BTC", "ETH", "BNB", "SOL", "ADA", "XRP", "DOGE", "MATIC", "DOT", "AVAX", "LINK", "UNI", "ATOM", "NEAR"]
        symbols.extend(crypto_symbols)

        updated = 0
        errors = 0

        for symbol in symbols:
            try:
                # Get latest data
                end = datetime.now(UTC)
                start = end - timedelta(days=5)

                data = await self.get_historical(symbol, start, end, "1d")
                if data:
                    # Calculate indicators
                    indicators = await self.calculate_technical_indicators(symbol)

                    # Apply indicators to latest record
                    for md in data:
                        for key, value in indicators.items():
                            setattr(md, key, Decimal(str(value)) if value else None)

                    saved = await self.save_market_data(data)
                    updated += saved

            except Exception as e:
                logger.error(f"Error updating market data for {symbol}: {e}")
                errors += 1

        return {"updated": updated, "errors": errors, "symbols": len(symbols)}
