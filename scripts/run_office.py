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
    YahooProvider,
    NSEProvider,
    AlphaVantageProvider,
    NewsProvider,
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
from src.trading.portfolio import PortfolioManager
from src.agents import (
    CEOAgent,
    CFOAgent,
    CTOAgent,
    RiskOfficerAgent,
    ComplianceOfficerAgent,
    HeadOfResearchAgent,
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

        # Initialize all providers
        for name, provider in self.data_providers.items():
            try:
                await provider.initialize()
                logger.info(f"Provider {name} initialized")
            except Exception as e:
                logger.error(f"Failed to initialize provider {name}: {e}")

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

        from sqlalchemy.ext.asyncio import create_async_engine
        from src.models.base import Base

        engine = create_async_engine(settings.database.url, echo=settings.database.echo)

        self.portfolio_manager = PortfolioManager(engine)
        self.trading_engine = PaperTradingEngine(
            portfolio_manager=self.portfolio_manager,
            settings=settings.trading,
        )

        await self.trading_engine.initialize()
        logger.info("Trading engine initialized")

    async def _init_agents(self) -> None:
        """Initialize all agents."""
        logger.info("Initializing agents...")

        # Load agents from database
        from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
        from src.models.agent import Agent as AgentModel
        from sqlalchemy import select

        engine = create_async_engine(settings.database.url, echo=settings.database.echo)

        async with AsyncSession(engine) as session:
            result = await session.execute(select(AgentModel).where(AgentModel.is_active == True))
            agent_models = result.scalars().all()

        # Create agent instances
        agent_classes = {
            "ceo": CEOAgent,
            "cfo": CFOAgent,
            "cto": CTOAgent,
            "risk_officer": RiskOfficerAgent,
            "compliance_officer": ComplianceOfficerAgent,
            "head_of_research": HeadOfResearchAgent,
            "fundamental_analyst": FundamentalAnalystAgent,
            "technical_analyst": TechnicalAnalystAgent,
            "macro_analyst": MacroAnalystAgent,
            "head_of_trading": HeadOfTradingAgent,
            "execution_trader": ExecutionTraderAgent,
            "portfolio_manager": PortfolioManagerAgent,
        }

        for agent_model in agent_models:
            cls = agent_classes.get(agent_model.agent_id)
            if cls:
                agent = cls(
                    agent_id=agent_model.agent_id,
                    name=agent_model.name,
                    role=agent_model.role,
                    hierarchy_level=agent_model.hierarchy_level,
                    voting_weight=agent_model.voting_weight,
                    veto_power=agent_model.veto_power,
                    supervisor_id=agent_model.supervisor_id,
                    personality=agent_model.personality,
                    system_prompt=agent_model.system_prompt,
                    trading_engine=self.trading_engine,
                    data_providers=self.data_providers,
                )
                self.agents[agent_model.agent_id] = agent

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

    # Register signal handlers
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, office.signal_handler, sig, None)

    try:
        await office.initialize()
        await office.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        await office.shutdown()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())