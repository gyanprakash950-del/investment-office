"""Scheduler manager for 24/7 automated tasks with market hours awareness."""

import asyncio
import logging
from datetime import datetime, time, timedelta
from typing import Callable, Dict, List, Optional, Awaitable, Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from pytz import timezone

from src.config.settings import get_settings

logger = logging.getLogger(__name__)


class MarketHours:
    """Market hours configuration for Indian markets."""

    def __init__(self, tz: str = "Asia/Kolkata") -> None:
        self.tz = timezone(tz)
        self.market_open = time(9, 15)
        self.market_close = time(15, 30)
        self.pre_market_start = time(9, 0)
        self.post_market_end = time(16, 0)

    def is_market_open(self, dt: Optional[datetime] = None) -> bool:
        """Check if market is currently open."""
        if dt is None:
            dt = datetime.now(self.tz)

        # Check if weekday (Mon-Fri)
        if dt.weekday() >= 5:  # Saturday=5, Sunday=6
            return False

        current_time = dt.time()
        return self.market_open <= current_time <= self.market_close

    def is_pre_market(self, dt: Optional[datetime] = None) -> bool:
        """Check if in pre-market hours."""
        if dt is None:
            dt = datetime.now(self.tz)

        if dt.weekday() >= 5:
            return False

        current_time = dt.time()
        return self.pre_market_start <= current_time < self.market_open

    def is_post_market(self, dt: Optional[datetime] = None) -> bool:
        """Check if in post-market hours."""
        if dt is None:
            dt = datetime.now(self.tz)

        if dt.weekday() >= 5:
            return False

        current_time = dt.time()
        return self.market_close < current_time <= self.post_market_end

    def next_market_open(self, dt: Optional[datetime] = None) -> datetime:
        """Get next market open datetime."""
        if dt is None:
            dt = datetime.now(self.tz)

        # If before market open today
        if dt.time() < self.market_open and dt.weekday() < 5:
            return dt.replace(hour=9, minute=15, second=0, microsecond=0)

        # Find next weekday
        days_ahead = 1
        while True:
            next_day = dt + timedelta(days=days_ahead)
            if next_day.weekday() < 5:
                return next_day.replace(hour=9, minute=15, second=0, microsecond=0)
            days_ahead += 1

    def next_market_close(self, dt: Optional[datetime] = None) -> datetime:
        """Get next market close datetime."""
        if dt is None:
            dt = datetime.now(self.tz)

        if dt.time() < self.market_close and dt.weekday() < 5:
            return dt.replace(hour=15, minute=30, second=0, microsecond=0)

        return self.next_market_open(dt)


class SchedulerManager:
    """
    Manages all scheduled tasks for the investment office.

    Features:
    - Market hours aware scheduling
    - 24/7 operation with different frequencies
    - Task prioritization
    - Health monitoring
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.scheduler = AsyncIOScheduler(timezone=self.settings.scheduler.timezone)
        self.market_hours = MarketHours(self.settings.scheduler.timezone)
        self._tasks: Dict[str, Dict] = {}
        self._running = False

    def add_interval_task(
        self,
        task_id: str,
        func: Callable[..., Awaitable[Any]],
        minutes: int,
        market_hours_only: bool = False,
        *args,
        **kwargs,
    ) -> None:
        """Add a task that runs at regular intervals."""
        trigger = IntervalTrigger(minutes=minutes, timezone=self.settings.scheduler.timezone)

        async def wrapped_func(*a, **kw):
            if market_hours_only and not self.market_hours.is_market_open():
                logger.debug(f"Skipping {task_id} - market closed")
                return
            try:
                await func(*a, **kw)
            except Exception as e:
                logger.error(f"Task {task_id} failed: {e}", exc_info=True)

        self.scheduler.add_job(
            wrapped_func,
            trigger=trigger,
            id=task_id,
            replace_existing=True,
            max_instances=1,
        )
        self._tasks[task_id] = {
            "type": "interval",
            "minutes": minutes,
            "market_hours_only": market_hours_only,
        }
        logger.info(f"Added interval task: {task_id} every {minutes} minutes")

    def add_cron_task(
        self,
        task_id: str,
        func: Callable[..., Awaitable[Any]],
        cron_expression: str,
        *args,
        **kwargs,
    ) -> None:
        """Add a task that runs on a cron schedule."""
        trigger = CronTrigger.from_crontab(cron_expression, timezone=self.settings.scheduler.timezone)

        async def wrapped_func(*a, **kw):
            try:
                await func(*a, **kw)
            except Exception as e:
                logger.error(f"Task {task_id} failed: {e}", exc_info=True)

        self.scheduler.add_job(
            wrapped_func,
            trigger=trigger,
            id=task_id,
            replace_existing=True,
            max_instances=1,
            args=args,
            kwargs=kwargs,
        )
        self._tasks[task_id] = {
            "type": "cron",
            "expression": cron_expression,
        }
        logger.info(f"Added cron task: {task_id} with schedule {cron_expression}")

    def add_market_open_task(self, task_id: str, func: Callable, *args, **kwargs) -> None:
        """Add task that runs at market open."""
        self.add_cron_task(
            task_id, func,
            "15 9 * * 1-5",  # 9:15 AM Mon-Fri
            *args, **kwargs
        )

    def add_market_close_task(self, task_id: str, func: Callable, *args, **kwargs) -> None:
        """Add task that runs at market close."""
        self.add_cron_task(
            task_id, func,
            "30 15 * * 1-5",  # 3:30 PM Mon-Fri
            *args, **kwargs
        )

    def add_pre_market_task(self, task_id: str, func: Callable, *args, **kwargs) -> None:
        """Add task that runs in pre-market."""
        self.add_cron_task(
            task_id, func,
            "0 9 * * 1-5",  # 9:00 AM Mon-Fri
            *args, **kwargs
        )

    def add_post_market_task(self, task_id: str, func: Callable, *args, **kwargs) -> None:
        """Add task that runs after market close."""
        self.add_cron_task(
            task_id, func,
            "0 16 * * 1-5",  # 4:00 PM Mon-Fri
            *args, **kwargs
        )

    def add_daily_task(
        self,
        task_id: str,
        func: Callable,
        *,
        hour: int = 0,
        minute: int = 0,
        **kwargs,
    ) -> None:
        """Add task that runs once daily (hour/minute must be keyword args)."""
        self.add_cron_task(
            task_id, func,
            f"{minute} {hour} * * *",
            **kwargs
        )

    def add_weekly_task(
        self,
        task_id: str,
        func: Callable,
        day_of_week: int = 0,  # Monday = 0
        hour: int = 0,
        minute: int = 0,
        *args,
        **kwargs,
    ) -> None:
        """Add task that runs weekly."""
        self.add_cron_task(
            task_id, func,
            f"{minute} {hour} * * {day_of_week}",
            *args, **kwargs
        )

    def remove_task(self, task_id: str) -> bool:
        """Remove a scheduled task."""
        try:
            self.scheduler.remove_job(task_id)
            self._tasks.pop(task_id, None)
            logger.info(f"Removed task: {task_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove task {task_id}: {e}")
            return False

    def pause_task(self, task_id: str) -> bool:
        """Pause a scheduled task."""
        try:
            self.scheduler.pause_job(task_id)
            return True
        except Exception:
            return False

    def resume_task(self, task_id: str) -> bool:
        """Resume a paused task."""
        try:
            self.scheduler.resume_job(task_id)
            return True
        except Exception:
            return False

    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Get status of a task."""
        job = self.scheduler.get_job(task_id)
        if not job:
            return None

        return {
            "id": task_id,
            "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            "pending": job.pending,
            **self._tasks.get(task_id, {}),
        }

    def get_all_tasks(self) -> List[Dict]:
        """Get status of all tasks."""
        return [self.get_task_status(tid) for tid in self._tasks.keys()]

    def start(self) -> None:
        """Start the scheduler."""
        if not self._running:
            self.scheduler.start()
            self._running = True
            logger.info("Scheduler started")

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown the scheduler."""
        if self._running:
            self.scheduler.shutdown(wait=wait)
            self._running = False
            logger.info("Scheduler shutdown")


# Default scheduler instance
scheduler_manager = SchedulerManager()


def setup_default_tasks(
    data_providers: Dict,
    trading_engine: Optional[object] = None,
    agents: Optional[Dict] = None,
    bot: Optional[object] = None,
) -> None:
    """Setup default scheduled tasks for the investment office."""

    # Market hours tasks (high frequency)
    scheduler_manager.add_interval_task(
        "fetch_realtime_quotes",
        data_providers.get("fetch_all_quotes"),
        minutes=1,
        market_hours_only=True,
    )

    scheduler_manager.add_interval_task(
        "fetch_index_quotes",
        data_providers.get("fetch_index_quotes"),
        minutes=1,
        market_hours_only=True,
    )

    scheduler_manager.add_interval_task(
        "update_positions_pnl",
        trading_engine.update_positions_pnl if trading_engine else lambda: None,
        minutes=1,
        market_hours_only=True,
    )

    # Market hours tasks (medium frequency)
    scheduler_manager.add_interval_task(
        "fetch_option_chain",
        data_providers.get("fetch_option_chain"),
        minutes=5,
        market_hours_only=True,
    )

    scheduler_manager.add_interval_task(
        "check_risk_limits",
        trading_engine.check_risk_limits if trading_engine else lambda: None,
        minutes=5,
        market_hours_only=True,
    )

    # After hours tasks
    scheduler_manager.add_interval_task(
        "fetch_fundamentals",
        data_providers.get("fetch_fundamentals"),
        minutes=60,
        market_hours_only=False,
    )

    scheduler_manager.add_interval_task(
        "fetch_news",
        data_providers.get("fetch_news"),
        minutes=30,
        market_hours_only=False,
    )

    # Market open/close tasks
    scheduler_manager.add_market_open_task(
        "market_open_routine",
        run_market_open_routine,
        data_providers, trading_engine, agents, bot
    )

    scheduler_manager.add_market_close_task(
        "market_close_routine",
        run_market_close_routine,
        data_providers, trading_engine, agents, bot
    )

    # Daily tasks
    scheduler_manager.add_daily_task(
        "create_portfolio_snapshot",
        trading_engine.create_portfolio_snapshot if trading_engine else lambda: None,
        hour=16, minute=0,  # 4 PM after market close
    )

    scheduler_manager.add_daily_task(
        "run_agent_deliberation",
        run_daily_agent_deliberation,
        hour=7, minute=0,  # 7 AM before market
        agents=agents,
    )

    scheduler_manager.add_daily_task(
        "fetch_macro_data",
        data_providers.get("fetch_macro"),
        hour=6, minute=0,
    )

    scheduler_manager.add_daily_task(
        "generate_research_reports",
        agents.get("head_of_research").generate_reports if agents and agents.get("head_of_research") else lambda: None,
        hour=8, minute=0,
    )

    # Weekly tasks
    scheduler_manager.add_weekly_task(
        "weekly_rebalance_check",
        trading_engine.check_rebalancing if trading_engine else lambda: None,
        day_of_week=4,  # Friday
        hour=16, minute=30,
    )

    scheduler_manager.add_weekly_task(
        "weekly_performance_review",
        run_weekly_performance_review,
        day_of_week=4,  # Friday
        hour=17, minute=0,
        trading_engine=trading_engine, agents=agents, bot=bot,
    )


async def run_market_open_routine(
    data_providers: Dict,
    trading_engine: Optional[object],
    agents: Optional[Dict],
    bot: Optional[object],
) -> None:
    """Run tasks at market open."""
    logger.info("Running market open routine")
    # Refresh all quotes
    if data_providers.get("fetch_all_quotes"):
        await data_providers["fetch_all_quotes"]()

    # Check for any overnight orders
    if trading_engine and hasattr(trading_engine, "check_overnight_orders"):
        await trading_engine.check_overnight_orders()

    # Send market open alert
    if bot and hasattr(bot, "send_alert"):
        await bot.send_alert("info", "Market opened. Starting trading session.")


async def run_market_close_routine(
    data_providers: Dict,
    trading_engine: Optional[object],
    agents: Optional[Dict],
    bot: Optional[object],
) -> None:
    """Run tasks at market close."""
    logger.info("Running market close routine")

    # Cancel any remaining day orders
    if trading_engine and hasattr(trading_engine, "cancel_day_orders"):
        await trading_engine.cancel_day_orders()

    # Create portfolio snapshot
    if trading_engine and hasattr(trading_engine, "create_portfolio_snapshot"):
        await trading_engine.create_portfolio_snapshot()

    # Run end-of-day agent review
    if agents:
        for agent in agents.values():
            if hasattr(agent, "end_of_day_review"):
                await agent.end_of_day_review()

    # Send market close summary
    if bot and hasattr(bot, "send_alert"):
        await bot.send_alert("info", "Market closed. End of day processing complete.")


async def run_daily_agent_deliberation(agents: Optional[Dict]) -> None:
    """Run daily agent deliberation cycle."""
    logger.info("Running daily agent deliberation")
    if not agents:
        return

    # CEO sets daily strategy
    if agents.get("ceo") and hasattr(agents["ceo"], "deliberate"):
        await agents["ceo"].deliberate({"type": "daily_strategy"})

    # CFO allocates capital
    if agents.get("cfo") and hasattr(agents["cfo"], "deliberate"):
        await agents["cfo"].deliberate({"type": "capital_allocation"})

    # Risk officer reviews limits
    if agents.get("risk_officer") and hasattr(agents["risk_officer"], "deliberate"):
        await agents["risk_officer"].deliberate({"type": "risk_review"})

    # Research head assigns coverage
    if agents.get("head_of_research") and hasattr(agents["head_of_research"], "deliberate"):
        await agents["head_of_research"].deliberate({"type": "research_coverage"})


async def run_weekly_performance_review(
    trading_engine: Optional[object],
    agents: Optional[Dict],
    bot: Optional[object],
) -> None:
    """Run weekly performance review."""
    logger.info("Running weekly performance review")

    if trading_engine and hasattr(trading_engine, "get_weekly_performance"):
        performance = await trading_engine.get_weekly_performance()

    if agents.get("ceo") and hasattr(agents["ceo"], "weekly_review"):
        await agents["ceo"].weekly_review(performance)

    if bot and hasattr(bot, "send_alert"):
        await bot.send_alert("info", "Weekly performance review completed.")