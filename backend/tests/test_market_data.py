"""Tests for market data service and providers."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.market_data import (
    BinanceProvider,
    CoinGeckoProvider,
    MarketDataService,
    QuoteData,
    YahooProvider,
)


class TestCoinGeckoProvider:
    """Tests for CoinGeckoProvider."""

    @pytest.fixture
    def provider(self):
        from asyncio_throttle import Throttler
        return CoinGeckoProvider(Throttler(rate_limit=10))

    @pytest.mark.asyncio
    async def test_map_symbol(self, provider):
        """Test symbol mapping to CoinGecko IDs."""
        assert await provider._map_symbol("BTC") == "bitcoin"
        assert await provider._map_symbol("ETH") == "ethereum"
        assert await provider._map_symbol("UNKNOWN") == "unknown"

    @pytest.mark.asyncio
    async def test_get_quote_success(self, provider):
        """Test successful quote retrieval."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "bitcoin": {
                "usd": 50000,
                "usd_24h_change": 2.5,
                "usd_24h_vol": 1000000,
            }
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(provider.client, "get", new_callable=AsyncMock, return_value=mock_response):
            quote = await provider.get_quote("BTC")

        assert quote is not None
        assert quote.symbol == "BTC"
        assert quote.price == 50000
        assert quote.change_pct == 2.5

    @pytest.mark.asyncio
    async def test_get_quote_not_found(self, provider):
        """Test quote for unknown symbol."""
        mock_response = MagicMock()
        mock_response.json.return_value = {}
        mock_response.raise_for_status = MagicMock()

        with patch.object(provider.client, "get", new_callable=AsyncMock, return_value=mock_response):
            quote = await provider.get_quote("UNKNOWN")

        assert quote is None

    @pytest.mark.asyncio
    async def test_search_symbols(self, provider):
        """Test symbol search."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "coins": [
                {"symbol": "btc", "name": "Bitcoin"},
                {"symbol": "eth", "name": "Ethereum"},
            ]
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(provider.client, "get", new_callable=AsyncMock, return_value=mock_response):
            results = await provider.search_symbols("BTC")

        assert len(results) == 2
        assert results[0]["symbol"] == "BTC"
        assert results[0]["exchange"] == "COINGECKO"


class TestBinanceProvider:
    """Tests for BinanceProvider."""

    @pytest.fixture
    def provider(self):
        from asyncio_throttle import Throttler
        return BinanceProvider(Throttler(rate_limit=10))

    @pytest.mark.asyncio
    async def test_get_quote_success(self, provider):
        """Test successful quote retrieval."""
        ticker_response = MagicMock()
        ticker_response.json.return_value = {
            "lastPrice": "50000",
            "priceChangePercent": "2.5",
            "volume": "1000000",
            "highPrice": "51000",
            "lowPrice": "49000",
        }
        ticker_response.raise_for_status = MagicMock()

        depth_response = MagicMock()
        depth_response.json.return_value = {
            "bids": [["50000", "1.5"]],
            "asks": [["50001", "2.0"]],
        }
        depth_response.raise_for_status = MagicMock()

        async def mock_get(url, params=None):
            if "ticker/24hr" in url:
                return ticker_response
            if "depth" in url:
                return depth_response
            return MagicMock()

        with patch.object(provider.client, "get", new_callable=AsyncMock, side_effect=mock_get):
            quote = await provider.get_quote("BTC")

        assert quote is not None
        assert quote.symbol == "BTC"
        assert quote.price == 50000
        assert quote.bid == 50000
        assert quote.ask == 50001

    @pytest.mark.asyncio
    async def test_get_quote_not_found(self, provider):
        """Test quote for unknown symbol."""
        import httpx

        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Not Found", request=MagicMock(), response=MagicMock(status_code=400)
        )

        with patch.object(provider.client, "get", new_callable=AsyncMock, return_value=mock_response):
            quote = await provider.get_quote("UNKNOWN")

        assert quote is None

    @pytest.mark.asyncio
    async def test_search_symbols(self, provider):
        """Test symbol search."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "symbols": [
                {"baseAsset": "BTC", "quoteAsset": "USDT", "status": "TRADING", "symbol": "BTCUSDT"},
                {"baseAsset": "ETH", "quoteAsset": "USDT", "status": "TRADING", "symbol": "ETHUSDT"},
            ]
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(provider.client, "get", new_callable=AsyncMock, return_value=mock_response):
            results = await provider.search_symbols("BTC")

        assert len(results) == 1
        assert results[0]["symbol"] == "BTC"
        assert results[0]["exchange"] == "BINANCE"


class TestYahooProvider:
    """Tests for YahooProvider."""

    @pytest.fixture
    def provider(self):
        from asyncio_throttle import Throttler
        return YahooProvider(Throttler(rate_limit=10))

    @pytest.mark.asyncio
    async def test_get_quote_success(self, provider):
        """Test successful quote retrieval."""
        mock_ticker = MagicMock()
        mock_ticker.info = {
            "regularMarketPrice": 50000,
            "bid": 49999,
            "ask": 50001,
            "bidSize": 100,
            "askSize": 100,
            "regularMarketVolume": 1000000,
            "regularMarketChange": 1000,
            "regularMarketChangePercent": 2.0,
            "regularMarketDayHigh": 51000,
            "regularMarketDayLow": 49000,
        }

        with patch("yfinance.Ticker", return_value=mock_ticker):
            quote = await provider.get_quote("RELIANCE")

        assert quote is not None
        assert quote.symbol == "RELIANCE"
        assert quote.price == 50000


class TestMarketDataService:
    """Tests for MarketDataService."""

    @pytest.fixture
    def mock_session(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        with patch("app.services.market_data.settings") as mock_settings:
            mock_settings.rate_limit_requests_per_second = 10
            mock_settings.primary_data_provider = "yahoo"
            mock_settings.alpha_vantage_api_key = None
            mock_settings.cache_duration_seconds = 60
            return MarketDataService(mock_session)

    @pytest.mark.asyncio
    async def test_init_providers(self, service):
        """Test that all providers are initialized."""
        assert "yahoo" in service.providers
        assert "nse" in service.providers
        assert "coingecko" in service.providers
        assert "binance" in service.providers
        assert "alpha_vantage" not in service.providers

    @pytest.mark.asyncio
    async def test_get_quote_uses_primary(self, service):
        """Test get_quote uses primary provider by default."""
        mock_quote = QuoteData(
            symbol="BTC", price=50000, bid=50000, ask=50000,
            bid_size=0, ask_size=0, volume=1000000,
            change=1000, change_pct=2.0, high=51000, low=49000,
            timestamp=datetime.now(UTC)
        )

        service.providers["yahoo"].get_quote = AsyncMock(return_value=mock_quote)

        quote = await service.get_quote("BTC")

        assert quote == mock_quote
        service.providers["yahoo"].get_quote.assert_called_once_with("BTC")

    @pytest.mark.asyncio
    async def test_get_quote_specific_provider(self, service):
        """Test get_quote with specific provider."""
        mock_quote = QuoteData(
            symbol="BTC", price=50000, bid=50000, ask=50000,
            bid_size=0, ask_size=0, volume=1000000,
            change=1000, change_pct=2.0, high=51000, low=49000,
            timestamp=datetime.now(UTC)
        )

        service.providers["coingecko"].get_quote = AsyncMock(return_value=mock_quote)

        quote = await service.get_quote("BTC", provider="coingecko")

        assert quote == mock_quote
        service.providers["coingecko"].get_quote.assert_called_once_with("BTC")

    @pytest.mark.asyncio
    async def test_search_symbols_fallback(self, service):
        """Test search falls back to other providers."""
        service.providers["yahoo"].search_symbols = AsyncMock(return_value=[])
        service.providers["coingecko"].search_symbols = AsyncMock(
            return_value=[{"symbol": "BTC", "name": "Bitcoin", "exchange": "COINGECKO", "type": "crypto"}]
        )

        results = await service.search_symbols("BTC")

        assert len(results) == 1
        assert results[0]["symbol"] == "BTC"
        service.providers["yahoo"].search_symbols.assert_called_once()
        service.providers["coingecko"].search_symbols.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
