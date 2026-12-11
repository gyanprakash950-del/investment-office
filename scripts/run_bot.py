#!/usr/bin/env python
"""Entry point to run just the Telegram bot (lightweight mode)."""

import asyncio
import logging
import signal
import sys

from src.config.settings import get_settings
from src.data.providers import (
    YahooFinanceProvider as YahooProvider,
    NSEProvider,
    AlphaVantageProvider,
    NewsAPIProvider as NewsProvider,
)
from src.data.repository import (
    SymbolRepository,
    QuoteRepository,
    PortfolioRepository,
    PositionRepository,
    OrderRepository,
    TradeRepository,
    AgentRepository,
)
from src.trading.engine import PaperTradingEngine
from src.trading.portfolio import Portfolio as PortfolioManager
from src.agents import (
    CEOAgent,
    CFOAgent,
    RiskOfficerAgent,
    ComplianceOfficerAgent,
    FundamentalAnalystAgent,
    TechnicalAnalystAgent,
    MacroAnalystAgent,
    HeadOfTradingAgent,
    ExecutionTraderAgent,
    PortfolioManagerAgent,
)
from src.bot.main import TelegramBot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


class BotRunner:
    """Lightweight bot runner without web dashboard or scheduler."""

    def __init__(self) -> None:
        self.data_providers = {}
        self.trading_engine = None
        self.portfolio_manager = None
        self.agents = {}
        self.telegram_bot = None
        self._shutdown_event = asyncio.Event()

    async def initialize(self) -> None:
        """Initialize all components."""
        logger.info("Initializing Telegram Bot...")

        # Initialize data providers
        await self._init_data_providers()

        # Initialize trading engine and portfolio manager
        await self._init_trading()

        # Initialize agents
        await self._init_agents()

        # Initialize Telegram bot
        await self._init_bot()

        logger.info("Bot initialized successfully")

    async def _init_data_providers(self) -> None:
        """Initialize data providers."""
        logger.info("Initializing data providers...")

        self.data_providers["yahoo"] = YahooProvider()
        self.data_providers["nse"] = NSEProvider()
        self.data_providers["alpha_vantage"] = AlphaVantageProvider()
        self.data_providers["news"] = NewsProvider()

        for name, provider in self.data_providers.items():
            logger.info(f"Provider {name} created")

        # Create aggregated fetch functions for scheduler
        async def fetch_all_quotes():
            for provider in self.data_providers.values():
                if hasattr(provider, "fetch_all_quotes"):
                    await provider.fetch_all_quotes()

        async def fetch_index_quotes():
            for provider in self.data_providers.values():
                if hasattr(provider, "fetch_index_quotes"):
                    await provider.fetch_index_quotes()

        async def fetch_fundamentals():
            for provider in self.data_providers.values():
                if hasattr(provider, "fetch_fundamentals"):
                    await provider.fetch_fundamentals()

        async def fetch_news():
            for provider in self.data_providers.values():
                if hasattr(provider, "fetch_news"):
                    await provider.fetch_news()

        async def fetch_macro():
            for provider in self.data_providers.values():
                if hasattr(provider, "fetch_macro"):
                    await provider.fetch_macro()

        async def fetch_option_chain():
            for provider in self.data_providers.values():
                if hasattr(provider, "fetch_option_chain"):
                    await provider.fetch_option_chain()

        # Attach to data_providers for scheduler access
        self.data_providers["fetch_all_quotes"] = fetch_all_quotes
        self.data_providers["fetch_index_quotes"] = fetch_index_quotes
        self.data_providers["fetch_fundamentals"] = fetch_fundamentals
        self.data_providers["fetch_news"] = fetch_news
        self.data_providers["fetch_macro"] = fetch_macro
        self.data_providers["fetch_option_chain"] = fetch_option_chain

    async def _init_trading(self) -> None:
        """Initialize trading engine and portfolio manager."""
        logger.info("Initializing trading engine...")

        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
        from src.models.base import Base
        from decimal import Decimal

        engine = create_async_engine(settings.database.url, echo=settings.database.echo)
        session = AsyncSession(engine)

        # Create portfolio with initial capital
        initial_capital = Decimal(str(settings.trading.initial_capital))
        self.portfolio_manager = PortfolioManager(
            portfolio_id=1,
            cash=initial_capital,
            initial_capital=initial_capital,
        )
        self.trading_engine = PaperTradingEngine(
            session=session,
            portfolio_id=1,
            initial_capital=initial_capital,
        )

        logger.info("Trading engine initialized")

    async def _init_agents(self) -> None:
        """Initialize all agents."""
        logger.info("Initializing agents...")

        from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
        from src.models.agent import Agent as AgentModel
        from sqlalchemy import select

        engine = create_async_engine(settings.database.url, echo=settings.database.echo)
        session = AsyncSession(engine)

        async with session as s:
            result = await s.execute(select(AgentModel).where(AgentModel.is_active == True))
            agent_models = result.scalars().all()

        # Create agent instances with minimal parameters
        for agent_model in agent_models:
            agent_id = agent_model.agent_id
            try:
                if agent_id == "ceo":
                    agent = CEOAgent()
                elif agent_id == "cfo":
                    agent = CFOAgent()
                elif agent_id == "risk_officer":
                    agent = RiskOfficerAgent()
                elif agent_id == "compliance_officer":
                    agent = ComplianceOfficerAgent()
                elif agent_id == "fundamental_analyst":
                    agent = FundamentalAnalystAgent()
                elif agent_id == "technical_analyst":
                    agent = TechnicalAnalystAgent()
                elif agent_id == "macro_analyst":
                    agent = MacroAnalystAgent()
                elif agent_id == "head_of_trading":
                    agent = HeadOfTradingAgent()
                elif agent_id == "execution_trader":
                    agent = ExecutionTraderAgent()
                elif agent_id == "portfolio_manager":
                    agent = PortfolioManagerAgent()
                else:
                    continue

                self.agents[agent_id] = agent
                logger.info(f"Created agent: {agent_id}")
            except Exception as e:
                logger.error(f"Failed to create agent {agent_id}: {e}")

        # Build hierarchy
        for agent in self.agents.values():
            if agent.supervisor_id and agent.supervisor_id in self.agents:
                agent.set_supervisor(self.agents[agent.supervisor_id])

        logger.info(f"Initialized {len(self.agents)} agents")

    async def _init_bot(self) -> None:
        """Initialize Telegram bot."""
        logger.info("Initializing Telegram bot...")

        if settings.telegram.bot_token and settings.telegram.chat_id:
            self.telegram_bot = TelegramBot(
                token=settings.telegram.bot_token,
                chat_id=settings.telegram.chat_id,
                trading_engine=self.trading_engine,
                agents=self.agents,
                data_providers=self.data_providers,
            )
            await self.telegram_bot.initialize()
            logger.info("Telegram bot initialized")
        else:
            logger.error("Telegram bot token or chat_id not configured!")
            raise ValueError("Telegram configuration missing")

    async def start(self) -> None:
        """Start the bot."""
        logger.info("Starting Telegram Bot...")

        if self.telegram_bot:
            await self.telegram_bot.start()

            # Send startup notification
            if hasattr(self.telegram_bot, "send_alert"):
                await self.telegram_bot.send_alert(
                    "info",
                    "🤖 Investment Office Bot started!\n"
                    "Type /help for available commands."
                )

        logger.info("Bot started successfully")
        await self._shutdown_event.wait()

    async def shutdown(self) -> None:
        """Graceful shutdown."""
        logger.info("Shutting down bot...")

        if self.telegram_bot and hasattr(self.telegram_bot, "send_alert"):
            await self.telegram_bot.send_alert("info", "🤖 Bot shutting down...")

        # Shutdown data providers
        for name, provider in self.data_providers.items():
            if hasattr(provider, "close"):
                try:
                    await provider.close()
                except Exception as e:
                    logger.error(f"Error closing provider {name}: {e}")

        logger.info("Bot shutdown complete")
        self._shutdown_event.set()

    def signal_handler(self, signum, frame) -> None:
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, initiating shutdown...")
        asyncio.create_task(self.shutdown())


async def main() -> None:
    """Main entry point."""
    runner = BotRunner()

    # Register signal handlers (Windows-compatible)
    try:
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, runner.signal_handler, sig, None)
    except NotImplementedError:
        # Windows doesn't support add_signal_handler
        pass

    try:
        await runner.initialize()
        await runner.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        await runner.shutdown()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())