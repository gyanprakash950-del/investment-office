#!/usr/bin/env python
"""Main entry point to run the Investment Office system."""

import asyncio
import logging
import signal
import sys
from contextlib import asynccontextmanager

from src.config.settings import get_settings
from src.scheduler.manager import scheduler_manager, setup_default_tasks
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
from src.web.main import create_app
from src.bot.main import TelegramBot
import uvicorn

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


class InvestmentOffice:
    """Main Investment Office orchestrator."""

    def __init__(self) -> None:
        self.data_providers = {}
        self.trading_engine = None
        self.portfolio_manager = None
        self.agents = {}
        self.web_app = None
        self.telegram_bot = None
        self._shutdown_event = asyncio.Event()

    async def initialize(self) -> None:
        """Initialize all components."""
        logger.info("Initializing Investment Office...")

        # Initialize data providers
        await self._init_data_providers()

        # Initialize trading engine and portfolio manager
        await self._init_trading()

        # Initialize agents
        await self._init_agents()

        # Initialize scheduler
        await self._init_scheduler()

        # Initialize web dashboard
        await self._init_web()

        # Initialize Telegram bot
        await self._init_bot()

        logger.info("Investment Office initialized successfully")

    async def _init_data_providers(self) -> None:
        """Initialize data providers."""
        logger.info("Initializing data providers...")

        self.data_providers["yahoo"] = YahooProvider()
        self.data_providers["nse"] = NSEProvider()
        self.data_providers["alpha_vantage"] = AlphaVantageProvider()
        self.data_providers["news"] = NewsProvider()

        for name, provider in self.data_providers.items():
            logger.info(f"Provider {name} created")

        # Create aggregated fetch functions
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

    async def _init_scheduler(self) -> None:
        """Initialize scheduler with default tasks."""
        logger.info("Initializing scheduler...")

        setup_default_tasks(
            data_providers=self.data_providers,
            trading_engine=self.trading_engine,
            agents=self.agents,
            bot=self.telegram_bot,
        )

        scheduler_manager.start()
        logger.info("Scheduler started")

    async def _init_web(self) -> None:
        """Initialize web dashboard."""
        logger.info("Initializing web dashboard...")

        self.web_app = create_app(
            trading_engine=self.trading_engine,
            agents=self.agents,
            data_providers=self.data_providers,
        )

        config = uvicorn.Config(
            self.web_app,
            host=settings.web.host,
            port=settings.web.port,
            log_level="info",
        )
        self.web_server = uvicorn.Server(config)
        logger.info(f"Web dashboard will run on http://{settings.web.host}:{settings.web.port}")

    async def _init_bot(self) -> None:
        """Initialize Telegram bot."""
        logger.info("Initializing Telegram bot...")

        if (settings.api_keys.telegram_bot_token and
            settings.api_keys.telegram_bot_token != "your_bot_token_from_botfather" and
            settings.api_keys.telegram_chat_id):
            self.telegram_bot = TelegramBot(
                token=settings.api_keys.telegram_bot_token,
                chat_id=settings.api_keys.telegram_chat_id,
                trading_engine=self.trading_engine,
                agents=self.agents,
                data_providers=self.data_providers,
            )
            try:
                await self.telegram_bot.initialize()
                logger.info("Telegram bot initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Telegram bot: {e}")
                self.telegram_bot = None
        else:
            logger.warning("Telegram bot token or chat_id not configured, skipping bot")

    async def start(self) -> None:
        """Start all services."""
        logger.info("Starting Investment Office...")

        # Start web server in background
        if self.web_app:
            asyncio.create_task(self.web_server.serve())

        # Start Telegram bot
        if self.telegram_bot:
            asyncio.create_task(self.telegram_bot.start())

        # Send startup notification
        if self.telegram_bot and hasattr(self.telegram_bot, "send_alert"):
            await self.telegram_bot.send_alert(
                "info",
                "🏦 Investment Office started successfully!\n"
                f"Web dashboard: http://{settings.web.host}:{settings.web.port}\n"
                "All agents active and monitoring markets."
            )

        logger.info("Investment Office started successfully")

        # Wait for shutdown signal
        await self._shutdown_event.wait()

    async def shutdown(self) -> None:
        """Graceful shutdown."""
        logger.info("Shutting down Investment Office...")

        if self.telegram_bot and hasattr(self.telegram_bot, "send_alert"):
            await self.telegram_bot.send_alert("info", "🏦 Investment Office shutting down...")

        # Shutdown scheduler
        scheduler_manager.shutdown(wait=True)

        # Shutdown data providers
        for name, provider in self.data_providers.items():
            if hasattr(provider, "close"):
                try:
                    await provider.close()
                except Exception as e:
                    logger.error(f"Error closing provider {name}: {e}")

        # Shutdown web server
        if hasattr(self, "web_server"):
            self.web_server.should_exit = True

        logger.info("Investment Office shutdown complete")
        self._shutdown_event.set()

    def signal_handler(self, signum, frame) -> None:
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, initiating shutdown...")
        asyncio.create_task(self.shutdown())


async def main() -> None:
    """Main entry point."""
    office = InvestmentOffice()

    # Register signal handlers (Windows-compatible)
    try:
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, office.signal_handler, sig, None)
    except NotImplementedError:
        # Windows doesn't support add_signal_handler
        pass

    try:
        await office.initialize()
        await office.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        await office.shutdown()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())