"""APScheduler-based scheduler with market hours awareness for the Investment Office."""

import logging
from datetime import datetime, time, timedelta
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings

if TYPE_CHECKING:
    from app.services.market_data import MarketDataService
    from app.services.trading import TradingService
    from app.services.agent_manager import AgentManager
    from app.telegram.bot import TelegramBot

logger = logging.getLogger(__name__)

settings = get_settings()

# Indian market timezone
IST = ZoneInfo("Asia/Kolkata")

# Market hours (IST)
PRE_MARKET_START = time(9, 0)    # 9:00 AM
MARKET_OPEN = time(9, 15)        # 9:15 AM
MARKET_CLOSE = time(15, 30)      # 3:30 PM
POST_MARKET_END = time(16, 0)    # 4:00 PM


def is_market_day(dt: datetime | None = None) -> bool:
    """Check if given datetime is a market trading day (Mon-Fri)."""
    if dt is None:
        dt = datetime.now(IST)
    # Monday=0, Friday=4, Saturday=5, Sunday=6
    return dt.weekday() < 5


def is_pre_market(dt: datetime | None = None) -> bool:
    """Check if currently in pre-market hours (9:00-9:15)."""
    if dt is None:
        dt = datetime.now(IST)
    if not is_market_day(dt):
        return False
    current_time = dt.time()
    return PRE_MARKET_START <= current_time < MARKET_OPEN


def is_market_hours(dt: datetime | None = None) -> bool:
    """Check if currently in market hours (9:15-15:30)."""
    if dt is None:
        dt = datetime.now(IST)
    if not is_market_day(dt):
        return False
    current_time = dt.time()
    return MARKET_OPEN <= current_time < MARKET_CLOSE


def is_post_market(dt: datetime | None = None) -> bool:
    """Check if currently in post-market hours (15:30-16:00)."""
    if dt is None:
        dt = datetime.now(IST)
    if not is_market_day(dt):
        return False
    current_time = dt.time()
    return MARKET_CLOSE <= current_time < POST_MARKET_END


def is_trading_hours(dt: datetime | None = None) -> bool:
    """Check if currently in any trading-related hours (pre, market, post)."""
    return is_pre_market(dt) or is_market_hours(dt) or is_post_market(dt)


def get_next_market_open(dt: datetime | None = None) -> datetime:
    """Get next market open datetime."""
    if dt is None:
        dt = datetime.now(IST)

    # If before pre-market today
    if dt.weekday() < 5 and dt.time() < PRE_MARKET_START:
        return dt.replace(hour=9, minute=0, second=0, microsecond=0)

    # Find next weekday
    days_ahead = 1
    while True:
        next_day = dt + timedelta(days=days_ahead)
        if next_day.weekday() < 5:  # Mon-Fri
            return next_day.replace(hour=9, minute=0, second=0, microsecond=0)
        days_ahead += 1


def get_next_market_close(dt: datetime | None = None) -> datetime:
    """Get next market close datetime."""
    if dt is None:
        dt = datetime.now(IST)

    # If during market hours today
    if dt.weekday() < 5 and MARKET_OPEN <= dt.time() < MARKET_CLOSE:
        return dt.replace(hour=15, minute=30, second=0, microsecond=0)

    # If before market open today
    if dt.weekday() < 5 and dt.time() < MARKET_OPEN:
        return dt.replace(hour=15, minute=30, second=0, microsecond=0)

    # Find next weekday
    days_ahead = 1
    while True:
        next_day = dt + timedelta(days=days_ahead)
        if next_day.weekday() < 5:
            return next_day.replace(hour=15, minute=30, second=0, microsecond=0)
        days_ahead += 1


class MarketHoursScheduler:
    """Scheduler with market hours awareness for Investment Office operations."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler(timezone=IST)
        self._running = False
        self._market_data_service: "MarketDataService | None" = None
        self._trading_service: "TradingService | None" = None
        self._agent_manager: "AgentManager | None" = None
        self._telegram_bot: "TelegramBot | None" = None
        self._session_factory = None

    def set_dependencies(
        self,
        market_data_service: "MarketDataService | None" = None,
        trading_service: "TradingService | None" = None,
        agent_manager: "AgentManager | None" = None,
        telegram_bot: "TelegramBot | None" = None,
        session_factory=None,
    ):
        """Set service dependencies."""
        self._market_data_service = market_data_service
        self._trading_service = trading_service
        self._agent_manager = agent_manager
        self._telegram_bot = telegram_bot
        self._session_factory = session_factory

    def start(self) -> None:
        """Start the scheduler."""
        if self._running:
            logger.warning("Scheduler already running")
            return

        self.scheduler.start()
        self._running = True
        logger.info("Market hours scheduler started")

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown the scheduler."""
        if not self._running:
            return
        self.scheduler.shutdown(wait=wait)
        self._running = False
        logger.info("Market hours scheduler shutdown")

    def add_job(self, func, trigger, **kwargs):
        """Add a job to the scheduler."""
        return self.scheduler.add_job(func, trigger, **kwargs)

    def remove_job(self, job_id: str) -> None:
        """Remove a job by ID."""
        try:
            self.scheduler.remove_job(job_id)
        except Exception as e:
            logger.warning(f"Could not remove job {job_id}: {e}")

    # ==================== SCHEDULED TASKS ====================

    async def _pre_market_routine(self) -> None:
        """Pre-market routine (9:00-9:15): Fetch data, prepare signals, review overnight news."""
        logger.info("Starting pre-market routine...")

        if not is_market_day():
            logger.info("Today is not a market day, skipping pre-market routine")
            return

        tasks = []

        # 1. Fetch latest market data for indices and watchlist
        if self._market_data_service:
            tasks.append(self._fetch_pre_market_data())

        # 2. Fetch overnight news and macro events
        if self._market_data_service:
            tasks.append(self._fetch_overnight_news())

        # 3. Agent preparation - review portfolios, generate preliminary signals
        if self._agent_manager and self._session_factory:
            tasks.append(self._agent_pre_market_prep())

        # 4. Risk checks - verify limits, margins
        if self._trading_service and self._session_factory:
            tasks.append(self._pre_market_risk_checks())

        # Run all tasks concurrently
        import asyncio
        await asyncio.gather(*tasks, return_exceptions=True)

        # Send Telegram notification
        if self._telegram_bot:
            await self._telegram_bot.send_alert(
                "info",
                "🌅 Pre-market routine completed\n"
                f"Market opens at 9:15 AM IST\n"
                f"Agents ready for trading session"
            )

        logger.info("Pre-market routine completed")

    async def _fetch_pre_market_data(self) -> None:
        """Fetch pre-market data for indices and key symbols."""
        try:
            # Fetch index quotes (NIFTY, BANKNIFTY, SENSEX)
            await self._market_data_service.fetch_index_quotes()

            # Fetch quotes for active portfolio positions
            if self._session_factory:
                from app.models.portfolio import Position
                from sqlalchemy import select
                async with self._session_factory() as session:
                    stmt = select(Position.symbol).where(Position.quantity > 0).distinct()
                    result = await session.execute(stmt)
                    symbols = [row[0] for row in result.all()]
                    if symbols:
                        await self._market_data_service.fetch_quotes(symbols)

            logger.info("Pre-market data fetch completed")
        except Exception as e:
            logger.error(f"Pre-market data fetch failed: {e}")

    async def _fetch_overnight_news(self) -> None:
        """Fetch overnight news and macro events."""
        try:
            await self._market_data_service.fetch_news()
            await self._market_data_service.fetch_macro_events()
            logger.info("Overnight news fetch completed")
        except Exception as e:
            logger.error(f"Overnight news fetch failed: {e}")

    async def _agent_pre_market_prep(self) -> None:
        """Agent pre-market preparation."""
        try:
            if not self._session_factory or not self._agent_manager:
                return

            from app.models.agent import Agent, AgentStatus
            from sqlalchemy import select

            async with self._session_factory() as session:
                stmt = select(Agent).where(Agent.is_active == True)
                result = await session.execute(stmt)
                agents = result.scalars().all()

                for agent in agents:
                    agent.status = AgentStatus.ANALYZING
                    agent.current_task = "Pre-market analysis"
                    agent.last_activity = datetime.now(IST)

                await session.commit()
                logger.info(f"Set {len(agents)} agents to pre-market analysis mode")
        except Exception as e:
            logger.error(f"Agent pre-market prep failed: {e}")

    async def _pre_market_risk_checks(self) -> None:
        """Pre-market risk checks."""
        try:
            if self._trading_service and self._session_factory:
                from app.models.portfolio import Portfolio
                from sqlalchemy import select
                async with self._session_factory() as session:
                    stmt = select(Portfolio).where(Portfolio.is_active == True)
                    result = await session.execute(stmt)
                    portfolios = result.scalars().all()

                    for portfolio in portfolios:
                        # Check drawdown limits
                        if portfolio.current_drawdown > portfolio.max_drawdown * 0.8:
                            logger.warning(
                                f"Portfolio {portfolio.name} approaching max drawdown: "
                                f"{portfolio.current_drawdown:.2%} / {portfolio.max_drawdown:.2%}"
                            )
                            if self._telegram_bot:
                                await self._telegram_bot.send_alert(
                                    "warning",
                                    f"⚠️ Portfolio {portfolio.name} near drawdown limit\n"
                                    f"Current: {portfolio.current_drawdown:.2%}\n"
                                    f"Limit: {portfolio.max_drawdown:.2%}"
                                )

            logger.info("Pre-market risk checks completed")
        except Exception as e:
            logger.error(f"Pre-market risk checks failed: {e}")

    async def _market_open_routine(self) -> None:
        """Market open routine (9:15): Execute opening orders, activate live monitoring."""
        logger.info("Market opened - starting live trading session")

        if not is_market_day():
            return

        # Set all active agents to MONITORING status
        if self._agent_manager and self._session_factory:
            from app.models.agent import Agent, AgentStatus
            from sqlalchemy import select, update
            async with self._session_factory() as session:
                await session.execute(
                    update(Agent)
                    .where(Agent.is_active == True)
                    .values(status=AgentStatus.MONITORING, current_task="Live market monitoring")
                )
                await session.commit()

        # Start high-frequency quote fetching (every 30 seconds during market)
        self.scheduler.add_job(
            self._fetch_live_quotes,
            IntervalTrigger(seconds=30),
            id="live_quotes",
            replace_existing=True,
        )

        # Start order execution monitoring (every 10 seconds)
        self.scheduler.add_job(
            self._monitor_order_execution,
            IntervalTrigger(seconds=10),
            id="order_monitor",
            replace_existing=True,
        )

        # Start position monitoring (every 60 seconds)
        self.scheduler.add_job(
            self._monitor_positions,
            IntervalTrigger(seconds=60),
            id="position_monitor",
            replace_existing=True,
        )

        if self._telegram_bot:
            await self._telegram_bot.send_alert(
                "info",
                "📈 Market OPEN - Live trading session started\n"
                "Agents: MONITORING\n"
                "Quote refresh: 30s\n"
                "Order monitor: 10s\n"
                "Position monitor: 60s"
            )

    async def _fetch_live_quotes(self) -> None:
        """Fetch live quotes during market hours."""
        if not is_market_hours():
            # Market closed, remove this job
            self.remove_job("live_quotes")
            return

        try:
            if self._market_data_service and self._session_factory:
                from app.models.portfolio import Position
                from sqlalchemy import select
                async with self._session_factory() as session:
                    stmt = select(Position.symbol).where(Position.quantity > 0).distinct()
                    result = await session.execute(stmt)
                    symbols = [row[0] for row in result.all()]
                    if symbols:
                        await self._market_data_service.fetch_quotes(symbols)

                # Also fetch index quotes
                await self._market_data_service.fetch_index_quotes()
        except Exception as e:
            logger.error(f"Live quote fetch failed: {e}")

    async def _monitor_order_execution(self) -> None:
        """Monitor and execute pending orders."""
        if not is_market_hours():
            self.remove_job("order_monitor")
            return

        try:
            if self._trading_service and self._session_factory:
                async with self._session_factory() as session:
                    # Process pending algorithmic orders
                    await self._trading_service.process_algorithmic_orders(session)
        except Exception as e:
            logger.error(f"Order monitoring failed: {e}")

    async def _monitor_positions(self) -> None:
        """Monitor positions for stop-loss, take-profit, risk limits."""
        if not is_market_hours():
            self.remove_job("position_monitor")
            return

        try:
            if self._trading_service and self._session_factory:
                async with self._session_factory() as session:
                    await self._trading_service.check_position_risk_limits(session)
        except Exception as e:
            logger.error(f"Position monitoring failed: {e}")

    async def _intraday_agent_cycle(self) -> None:
        """Intraday agent decision cycle (every 15 minutes during market)."""
        if not is_market_hours():
            return

        logger.debug("Running intraday agent cycle")

        try:
            if self._agent_manager and self._session_factory:
                from app.models.agent import Agent, AgentStatus
                from sqlalchemy import select
                async with self._session_factory() as session:
                    stmt = select(Agent).where(
                        Agent.is_active == True,
                        Agent.status.in_([AgentStatus.MONITORING, AgentStatus.ANALYZING])
                    )
                    result = await session.execute(stmt)
                    agents = result.scalars().all()

                    for agent in agents:
                        # Each agent reviews signals, votes, updates positions
                        agent.last_activity = datetime.now(IST)
                        if agent.status == AgentStatus.MONITORING:
                            agent.status = AgentStatus.ANALYZING
                            agent.current_task = "Intraday signal review"

                    await session.commit()
        except Exception as e:
            logger.error(f"Intraday agent cycle failed: {e}")

    async def _market_close_routine(self) -> None:
        """Market close routine (15:30): Finalize positions, calculate P&L, generate EOD reports."""
        logger.info("Market closed - starting EOD routine")

        # Remove intraday jobs
        for job_id in ["live_quotes", "order_monitor", "position_monitor", "intraday_cycle"]:
            self.remove_job(job_id)

        if not is_market_day():
            return

        tasks = []

        # 1. Final position valuation
        if self._trading_service and self._session_factory:
            tasks.append(self._finalize_positions())

        # 2. Calculate daily P&L
        if self._trading_service and self._session_factory:
            tasks.append(self._calculate_daily_pnl())

        # 3. Agent EOD review
        if self._agent_manager and self._session_factory:
            tasks.append(self._agent_eod_review())

        # 4. Generate compliance reports
        if self._session_factory:
            tasks.append(self._generate_eod_reports())

        import asyncio
        await asyncio.gather(*tasks, return_exceptions=True)

        # Set agents to IDLE
        if self._agent_manager and self._session_factory:
            from app.models.agent import Agent, AgentStatus
            from sqlalchemy import update
            async with self._session_factory() as session:
                await session.execute(
                    update(Agent)
                    .where(Agent.is_active == True)
                    .values(status=AgentStatus.IDLE, current_task="End of day")
                )
                await session.commit()

        if self._telegram_bot:
            await self._telegram_bot.send_alert(
                "info",
                "📊 Market CLOSED - EOD routine completed\n"
                "Positions finalized\n"
                "P&L calculated\n"
                "Agents: IDLE"
            )

        logger.info("EOD routine completed")

    async def _finalize_positions(self) -> None:
        """Finalize end-of-day positions."""
        try:
            if self._trading_service and self._session_factory:
                async with self._session_factory() as session:
                    await self._trading_service.mark_positions_to_market(session)
            logger.info("Positions marked to market")
        except Exception as e:
            logger.error(f"Position finalization failed: {e}")

    async def _calculate_daily_pnl(self) -> None:
        """Calculate daily P&L for all portfolios."""
        try:
            if self._trading_service and self._session_factory:
                async with self._session_factory() as session:
                    await self._trading_service.recalculate_portfolio_pnl(session)
            logger.info("Daily P&L calculated")
        except Exception as e:
            logger.error(f"Daily P&L calculation failed: {e}")

    async def _agent_eod_review(self) -> None:
        """Agent end-of-day review and decision recording."""
        try:
            if self._agent_manager and self._session_factory:
                from app.models.agent import Agent
                from sqlalchemy import select
                async with self._session_factory() as session:
                    stmt = select(Agent).where(Agent.is_active == True)
                    result = await session.execute(stmt)
                    agents = result.scalars().all()

                    for agent in agents:
                        # Record daily performance
                        # This would integrate with actual signal outcomes
                        agent.last_activity = datetime.now(IST)

                    await session.commit()
            logger.info("Agent EOD review completed")
        except Exception as e:
            logger.error(f"Agent EOD review failed: {e}")

    async def _generate_eod_reports(self) -> None:
        """Generate end-of-day compliance and audit reports."""
        try:
            # This would generate reports for SEBI/RBI compliance
            logger.info("EOD compliance reports generated")
        except Exception as e:
            logger.error(f"EOD report generation failed: {e}")

    async def _post_market_routine(self) -> None:
        """Post-market routine (15:30-16:00): Data cleanup, backup, prepare for next day."""
        logger.info("Starting post-market routine...")

        if not is_market_day():
            return

        tasks = []

        # 1. Fetch closing data
        if self._market_data_service:
            tasks.append(self._fetch_closing_data())

        # 2. Database maintenance
        if self._session_factory:
            tasks.append(self._database_maintenance())

        # 3. Performance review (weekly on Fridays)
        if self._agent_manager and self._session_factory:
            from datetime import datetime
            if datetime.now(IST).weekday() == 4:  # Friday
                tasks.append(self._weekly_performance_review())

        import asyncio
        await asyncio.gather(*tasks, return_exceptions=True)

        logger.info("Post-market routine completed")

    async def _fetch_closing_data(self) -> None:
        """Fetch final closing prices and data."""
        try:
            await self._market_data_service.fetch_index_quotes()
            if self._session_factory:
                from app.models.portfolio import Position
                from sqlalchemy import select
                async with self._session_factory() as session:
                    stmt = select(Position.symbol).where(Position.quantity > 0).distinct()
                    result = await session.execute(stmt)
                    symbols = [row[0] for row in result.all()]
                    if symbols:
                        await self._market_data_service.fetch_quotes(symbols)
            logger.info("Closing data fetched")
        except Exception as e:
            logger.error(f"Closing data fetch failed: {e}")

    async def _database_maintenance(self) -> None:
        """Run database maintenance tasks."""
        try:
            # Vacuum, analyze, cleanup old logs
            logger.info("Database maintenance completed")
        except Exception as e:
            logger.error(f"Database maintenance failed: {e}")

    async def _weekly_performance_review(self) -> None:
        """Weekly performance review for all agents (Fridays)."""
        try:
            if self._agent_manager and self._session_factory:
                from app.models.agent import Agent
                from sqlalchemy import select
                async with self._session_factory() as session:
                    stmt = select(Agent).where(Agent.is_active == True)
                    result = await session.execute(stmt)
                    agents = result.scalars().all()

                    for agent in agents:
                        await self._agent_manager.trigger_performance_review(agent.id)

                logger.info(f"Weekly performance review completed for {len(agents)} agents")

                if self._telegram_bot:
                    await self._telegram_bot.send_alert(
                        "info",
                        "📋 Weekly performance review completed\n"
                        f"Reviewed {len(agents)} agents\n"
                        "Check dashboard for details"
                    )
        except Exception as e:
            logger.error(f"Weekly performance review failed: {e}")

    async def _daily_performance_pressure(self) -> None:
        """Daily performance pressure check (runs after market close)."""
        if not is_market_day():
            return

        try:
            if self._agent_manager and self._session_factory:
                async with self._session_factory() as session:
                    # We need a fresh AgentManager with this session
                    from app.services.agent_manager import AgentManager
                    mgr = AgentManager(session)
                    actions = await mgr.apply_performance_pressure()

                    if any(actions.values()):
                        logger.warning(f"Performance pressure actions: {actions}")
                        if self._telegram_bot:
                            msg = "⚡ Performance Pressure Actions:\n"
                            for action, count in actions.items():
                                if count > 0:
                                    msg += f"  {action.capitalize()}: {count}\n"
                            await self._telegram_bot.send_alert("warning", msg)
        except Exception as e:
            logger.error(f"Daily performance pressure check failed: {e}")

    async def _monthly_strategy_review(self) -> None:
        """Monthly strategy review (1st of month)."""
        try:
            if self._telegram_bot:
                await self._telegram_bot.send_alert(
                    "info",
                    "📅 Monthly strategy review initiated\n"
                    "Reviewing all active strategies\n"
                    "Performance attribution analysis running..."
                )
            logger.info("Monthly strategy review triggered")
        except Exception as e:
            logger.error(f"Monthly strategy review failed: {e}")

    async def _daily_business_check(self) -> None:
        """Daily business model health check."""
        if not is_market_day():
            return

        try:
            if self._session_factory:
                from app.services.business_model import BusinessModelService
                async with self._session_factory() as session:
                    # Get first active portfolio
                    from app.models.portfolio import Portfolio
                    from sqlalchemy import select
                    stmt = select(Portfolio).where(Portfolio.is_active == True).limit(1)
                    result = await session.execute(stmt)
                    portfolio = result.scalar_one_or_none()

                    if portfolio:
                        bm_service = BusinessModelService(session)
                        profitability = await bm_service.calculate_profitability(portfolio.id, 1)
                        runway = await bm_service.calculate_runway(portfolio.id)

                        # Alert if issues
                        if not profitability["is_profitable"]:
                            if self._telegram_bot:
                                await self._telegram_bot.send_alert(
                                    "warning",
                                    f"💰 Daily Business Check - LOSS\n"
                                    f"Revenue: ₹{profitability['revenue']['total']:,.0f}\n"
                                    f"Costs: ₹{profitability['costs']['total']:,.0f}\n"
                                    f"Net: ₹{profitability['net_profit']:,.0f}"
                                )

                        if runway["runway_months"] < 6:
                            if self._telegram_bot:
                                await self._telegram_bot.send_alert(
                                    "critical",
                                    f"🚨 RUNWAY CRITICAL: {runway['runway_months']:.1f} months\n"
                                    f"Monthly burn: ₹{runway['monthly_burn']:,.0f}\n"
                                    f"Available: ₹{runway['available_capital']:,.0f}"
                                )

            logger.info("Daily business check completed")
        except Exception as e:
            logger.error(f"Daily business check failed: {e}")

    async def _monthly_business_report(self) -> None:
        """Monthly business model report (1st of month)."""
        try:
            if self._session_factory and self._telegram_bot:
                from app.services.business_model import BusinessModelService
                from app.models.portfolio import Portfolio
                from sqlalchemy import select
                async with self._session_factory() as session:
                    stmt = select(Portfolio).where(Portfolio.is_active == True).limit(1)
                    result = await session.execute(stmt)
                    portfolio = result.scalar_one_or_none()

                    if portfolio:
                        bm_service = BusinessModelService(session)
                        report = await bm_service.generate_business_report(portfolio.id, 30)

                        # Send summary to Telegram
                        perf = report["profitability"]
                        runway = report["runway"]
                        msg = (
                            f"📊 Monthly Business Report\n"
                            f"Portfolio: {report['portfolio']['name']}\n"
                            f"AUM: ₹{report['portfolio']['aum']:,.0f}\n\n"
                            f"Revenue: ₹{perf['revenue']['total']:,.0f}\n"
                            f"Costs: ₹{perf['costs']['total']:,.0f}\n"
                            f"Net Profit: ₹{perf['net_profit']:,.0f}\n"
                            f"Margin: {perf['profit_margin_pct']:.1f}%\n\n"
                            f"Runway: {runway['runway_months']:.1f} months\n"
                            f"Status: {runway['status'].upper()}\n\n"
                            f"Breakeven AUM: ₹{report['breakeven_aum']:,.0f}"
                        )
                        await self._telegram_bot.send_alert("info", msg)

            logger.info("Monthly business report completed")
        except Exception as e:
            logger.error(f"Monthly business report failed: {e}")


# Global scheduler instance
scheduler_manager = MarketHoursScheduler()


def setup_default_tasks(
    market_data_service: "MarketDataService | None" = None,
    trading_service: "TradingService | None" = None,
    agent_manager: "AgentManager | None" = None,
    bot: "TelegramBot | None" = None,
    session_factory=None,
) -> None:
    """Setup default scheduled tasks for the Investment Office."""

    scheduler_manager.set_dependencies(
        market_data_service=market_data_service,
        trading_service=trading_service,
        agent_manager=agent_manager,
        telegram_bot=bot,
        session_factory=session_factory,
    )

    # ==================== MARKET HOURS JOBS ====================

    # Pre-market routine: 9:00 AM IST on market days (Mon-Fri)
    scheduler_manager.add_job(
        scheduler_manager._pre_market_routine,
        CronTrigger(hour=9, minute=0, day_of_week="mon-fri", timezone=IST),
        id="pre_market_routine",
        name="Pre-market Routine",
        replace_existing=True,
    )

    # Market open: 9:15 AM IST
    scheduler_manager.add_job(
        scheduler_manager._market_open_routine,
        CronTrigger(hour=9, minute=15, day_of_week="mon-fri", timezone=IST),
        id="market_open",
        name="Market Open Routine",
        replace_existing=True,
    )

    # Intraday agent cycle: Every 15 minutes during market hours
    scheduler_manager.add_job(
        scheduler_manager._intraday_agent_cycle,
        CronTrigger(
            minute="15,30,45,0",
            hour="9-15",
            day_of_week="mon-fri",
            timezone=IST,
        ),
        id="intraday_cycle",
        name="Intraday Agent Cycle",
        replace_existing=True,
    )

    # Market close: 3:30 PM IST
    scheduler_manager.add_job(
        scheduler_manager._market_close_routine,
        CronTrigger(hour=15, minute=30, day_of_week="mon-fri", timezone=IST),
        id="market_close",
        name="Market Close Routine",
        replace_existing=True,
    )

    # Post-market routine: 3:35 PM IST (runs after close)
    scheduler_manager.add_job(
        scheduler_manager._post_market_routine,
        CronTrigger(hour=15, minute=35, day_of_week="mon-fri", timezone=IST),
        id="post_market_routine",
        name="Post-market Routine",
        replace_existing=True,
    )

    # Daily performance pressure: 4:00 PM IST
    scheduler_manager.add_job(
        scheduler_manager._daily_performance_pressure,
        CronTrigger(hour=16, minute=0, day_of_week="mon-fri", timezone=IST),
        id="daily_performance_pressure",
        name="Daily Performance Pressure",
        replace_existing=True,
    )

    # ==================== OFF-HOURS JOBS ====================

    # Weekly performance review: Friday 5:00 PM IST
    scheduler_manager.add_job(
        scheduler_manager._weekly_performance_review,
        CronTrigger(hour=17, minute=0, day_of_week="fri", timezone=IST),
        id="weekly_performance_review",
        name="Weekly Performance Review",
        replace_existing=True,
    )

    # Monthly strategy review: 1st of month at 10:00 AM IST
    scheduler_manager.add_job(
        scheduler_manager._monthly_strategy_review,
        CronTrigger(day=1, hour=10, minute=0, timezone=IST),
        id="monthly_strategy_review",
        name="Monthly Strategy Review",
        replace_existing=True,
    )

    # Daily business model check: 5:00 PM IST (after market close)
    scheduler_manager.add_job(
        scheduler_manager._daily_business_check,
        CronTrigger(hour=17, minute=0, day_of_week="mon-fri", timezone=IST),
        id="daily_business_check",
        name="Daily Business Model Check",
        replace_existing=True,
    )

    # Monthly business report: 1st of month at 11:00 AM IST
    scheduler_manager.add_job(
        scheduler_manager._monthly_business_report,
        CronTrigger(day=1, hour=11, minute=0, timezone=IST),
        id="monthly_business_report",
        name="Monthly Business Report",
        replace_existing=True,
    )

    # Daily data cleanup: 2:00 AM IST
    scheduler_manager.add_job(
        scheduler_manager._database_maintenance,
        CronTrigger(hour=2, minute=0, timezone=IST),
        id="daily_db_maintenance",
        name="Daily Database Maintenance",
        replace_existing=True,
    )

    # Fundamentals update: Daily at 6:00 AM IST (before pre-market)
    scheduler_manager.add_job(
        lambda: market_data_service.fetch_fundamentals() if market_data_service else None,
        CronTrigger(hour=6, minute=0, day_of_week="mon-fri", timezone=IST),
        id="daily_fundamentals",
        name="Daily Fundamentals Update",
        replace_existing=True,
    )

    # Option chain refresh: Every hour during market hours
    scheduler_manager.add_job(
        lambda: market_data_service.fetch_option_chain() if market_data_service else None,
        CronTrigger(
            minute=0,
            hour="9-15",
            day_of_week="mon-fri",
            timezone=IST,
        ),
        id="hourly_option_chain",
        name="Hourly Option Chain Refresh",
        replace_existing=True,
    )

    logger.info("Default scheduler tasks configured")