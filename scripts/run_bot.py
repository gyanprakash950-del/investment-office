#!/usr/bin/env python
"""Entry point to run just the Telegram bot (lightweight mode)."""

import asyncio
import logging
import signal
import sys

from src.config.settings import get_settings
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
            try:
                await provider.initialize()
                logger.info(f"Provider {name} initialized")
            except Exception as e:
                logger.error(f"Failed to initialize provider {name}: {e}")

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

        from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
        from src.models.agent import Agent as AgentModel
        from sqlalchemy import select

        engine = create_async_engine(settings.database.url, echo=settings.database.echo)

        async with AsyncSession(engine) as session:
            result = await session.execute(select(AgentModel).where(AgentModel.is_active == True))
            agent_models = result.scalars().all()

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

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, runner.signal_handler, sig, None)

    try:
        await runner.initialize()
        await runner.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        await runner.shutdown()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())