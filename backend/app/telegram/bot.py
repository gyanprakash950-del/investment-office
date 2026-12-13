"""Telegram bot for investment office."""

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from app.core.config import settings
from app.core.database import get_db as get_db_session
from app.services.agent_manager import AgentManager
from app.services.governance import GovernanceService
from app.services.market_data import MarketDataService
from app.services.portfolio import PortfolioService
from app.services.trading import TradingService

logger = logging.getLogger(__name__)


class InvestmentOfficeBot:
    """Telegram bot for investment office operations."""

    def __init__(self):
        self.application: Application | None = None
        self.authorized_users = settings.telegram_allowed_users or []

    def is_authorized(self, user_id: int) -> bool:
        """Check if user is authorized."""
        # Deny by default if no authorized users configured (security hardening)
        if not self.authorized_users:
            logger.warning(f"Telegram access denied for user {user_id}: no authorized users configured")
            return False
        return user_id in self.authorized_users

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start command."""
        if not self.is_authorized(update.effective_user.id):
            await update.message.reply_text("⛔ Unauthorized access.")
            return

        keyboard = [
            [InlineKeyboardButton("📊 Portfolio Overview", callback_data="portfolio_overview")],
            [InlineKeyboardButton("🤖 Agent Status", callback_data="agent_status")],
            [InlineKeyboardButton("📈 Market Data", callback_data="market_data")],
            [InlineKeyboardButton("📋 Orders", callback_data="orders_list")],
            [InlineKeyboardButton("🗳️ Governance", callback_data="governance")],
            [InlineKeyboardButton("⚙️ Settings", callback_data="settings")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "🏛️ *Investment Office Bot*\n\n"
            "Welcome to your investment office command center. "
            "Select an option below:",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Help command."""
        if not self.is_authorized(update.effective_user.id):
            return

        help_text = (
            "🏛️ *Investment Office Bot Commands*\n\n"
            "/start - Show main menu\n"
            "/help - Show this help\n"
            "/portfolio - Portfolio summary\n"
            "/agents - Agent status\n"
            "/market <symbol> - Get quote\n"
            "/orders - Recent orders\n"
            "/signals - Active signals\n"
            "/vote <deliberation_id> <for|against> - Cast vote\n"
            "/status - System status\n"
        )
        await update.message.reply_text(help_text, parse_mode="Markdown")

    async def portfolio_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Portfolio command."""
        if not self.is_authorized(update.effective_user.id):
            return

        async for db in get_db_session():
            portfolio_service = PortfolioService(db)
            portfolios = await portfolio_service.list_portfolios(limit=10)

            if not portfolios:
                await update.message.reply_text("No portfolios found.")
                return

            text = "📊 *Portfolio Overview*\n\n"
            for p in portfolios:
                text += (
                    f"*{p.name}*\n"
                    f"  Value: ₹{float(p.total_value):,.2f}\n"
                    f"  Cash: ₹{float(p.cash_balance):,.2f}\n"
                    f"  P&L: ₹{float(p.total_pnl):,.2f} ({p.total_return_pct:+.2f}%)\n"
                    f"  Status: {'🟢 Active' if p.is_active else '🔴 Inactive'}\n\n"
                )

            await update.message.reply_text(text, parse_mode="Markdown")
            break

    async def agents_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Agents command."""
        if not self.is_authorized(update.effective_user.id):
            return

        async for db in get_db_session():
            agent_manager = AgentManager(db)
            agents = await agent_manager.list_agents(limit=1000)

            text = "🤖 *Agent Status*\n\n"
            for a in agents:
                status_emoji = {
                    "idle": "🟢",
                    "working": "🟡",
                    "busy": "🟠",
                    "offline": "🔴",
                }.get(a.status.value, "⚪")

                text += (
                    f"{status_emoji} *{a.name}* (`{a.agent_id}`)\n"
                    f"  Role: {a.role.value}\n"
                    f"  Office: {a.office.name if a.office else 'N/A'}\n"
                    f"  Desk: {a.desk.desk_number if a.desk else 'N/A'}\n"
                    f"  Performance: {a.performance_score:.1f}%\n"
                    f"  Voting Weight: {a.voting_weight}\n"
                    f"  Veto: {'✅' if a.veto_power else '❌'}\n\n"
                )

            await update.message.reply_text(text, parse_mode="Markdown")
            break

    async def market_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Market data command."""
        if not self.is_authorized(update.effective_user.id):
            return

        if not context.args:
            await update.message.reply_text("Usage: /market <SYMBOL>")
            return

        symbol = context.args[0].upper()

        async for db in get_db_session():
            market_service = MarketDataService(db)
            quote = await market_service.get_latest_quote(symbol)

            if not quote:
                await update.message.reply_text(f"No data for {symbol}")
                return

            text = (
                f"📈 *{quote.symbol}*\n\n"
                f"Price: ₹{float(quote.close_price):,.2f}\n"
                f"Change: ₹{float(quote.change):+,.2f} ({float(quote.change_pct):+.2f}%)\n"
                f"Open: ₹{float(quote.open_price):,.2f}\n"
                f"High: ₹{float(quote.high_price):,.2f}\n"
                f"Low: ₹{float(quote.low_price):,.2f}\n"
                f"Volume: {quote.volume:,}\n"
                f"Time: {quote.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
            )
            await update.message.reply_text(text, parse_mode="Markdown")
            break

    async def orders_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Orders command."""
        if not self.is_authorized(update.effective_user.id):
            return

        async for db in get_db_session():
            trading_service = TradingService(db)
            orders = await trading_service.list_orders(limit=20)

            if not orders:
                await update.message.reply_text("No orders found.")
                return

            text = "📋 *Recent Orders*\n\n"
            for o in orders:
                side_emoji = "🟢" if o.side.value == "buy" else "🔴"
                status_emoji = {
                    "pending": "⏳",
                    "partial": "🔄",
                    "filled": "✅",
                    "cancelled": "❌",
                    "rejected": "🚫",
                }.get(o.status.value, "❓")

                text += (
                    f"{side_emoji} {status_emoji} *{o.symbol}* {o.side.value.upper()}\n"
                    f"  Qty: {float(o.quantity):,.0f} | Filled: {float(o.filled_quantity):,.0f}\n"
                    f"  Price: ₹{float(o.price):,.2f}" if o.price else f"  Market Order\n"
                    f"  Status: {o.status.value}\n"
                    f"  ID: `{o.order_id}`\n\n"
                )

            await update.message.reply_text(text, parse_mode="Markdown")
            break

    async def signals_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Signals command."""
        if not self.is_authorized(update.effective_user.id):
            return

        await update.message.reply_text("📊 Active signals feature coming soon...")

    async def vote_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Vote command."""
        if not self.is_authorized(update.effective_user.id):
            return

        if len(context.args) < 2:
            await update.message.reply_text("Usage: /vote <deliberation_id> <for|against> [reason]")
            return

        deliberation_id = int(context.args[0])
        vote_type = context.args[1].lower()
        reason = " ".join(context.args[2:]) if len(context.args) > 2 else None

        if vote_type not in ["for", "against"]:
            await update.message.reply_text("Vote type must be 'for' or 'against'")
            return

        async for db in get_db_session():
            governance_service = GovernanceService(db)

            # Find user's agent (simplified - would map telegram user to agent)
            agents = await governance_service.agent_manager.list_agents(is_active=True, limit=1)
            if not agents:
                await update.message.reply_text("No active agents found.")
                return

            agent = agents[0]

            from app.models.governance import VoteType
            from app.schemas.governance import VoteCreate

            try:
                vote = await governance_service.cast_vote(VoteCreate(
                    agent_id=agent.id,
                    deliberation_id=deliberation_id,
                    vote_type=VoteType.FOR if vote_type == "for" else VoteType.AGAINST,
                    reasoning=reason,
                ))
                await update.message.reply_text(
                    f"✅ Vote cast: {vote_type.upper()} on deliberation {deliberation_id}"
                )
            except Exception as e:
                await update.message.reply_text(f"❌ Error: {e}")
            break

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """System status command."""
        if not self.is_authorized(update.effective_user.id):
            return

        async for db in get_db_session():
            agent_manager = AgentManager(db)
            agents = await agent_manager.list_agents(is_active=True, limit=1000)
            portfolio_service = PortfolioService(db)
            portfolios = await portfolio_service.list_portfolios(is_active=True, limit=1000)
            trading_service = TradingService(db)
            orders = await trading_service.list_orders(status=None, limit=100)

            active_agents = len([a for a in agents if a.status.value in ["idle", "working", "busy"]])
            pending_orders = len([o for o in orders if o.status.value in ["pending", "partial"]])

            # Get connection count from ws manager
            from app.ws.server import manager as ws_manager

            text = (
                f"⚙️ *System Status*\n\n"
                f"🤖 Agents: {active_agents}/{len(agents)} active\n"
                f"📊 Portfolios: {len(portfolios)} active\n"
                f"📋 Orders: {pending_orders} pending\n"
                f"🔗 WebSocket: {ws_manager.get_connection_count()} connections\n"
                f"🕐 Updated: {__import__('datetime').datetime.utcnow().strftime('%H:%M:%S')}"
            )
            await update.message.reply_text(text, parse_mode="Markdown")
            break

    async def callback_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle callback queries."""
        query = update.callback_query
        await query.answer()

        if not self.is_authorized(query.from_user.id):
            await query.edit_message_text("⛔ Unauthorized")
            return

        data = query.data

        if data == "portfolio_overview":
            await self.portfolio_callback(query)
        elif data == "agent_status":
            await self.agents_callback(query)
        elif data == "market_data":
            await self.market_callback(query)
        elif data == "orders_list":
            await self.orders_callback(query)
        elif data == "governance":
            await self.governance_callback(query)
        elif data == "settings":
            await self.settings_callback(query)
        elif data.startswith("portfolio_"):
            await self.portfolio_detail_callback(query, data)
        elif data.startswith("agent_"):
            await self.agent_detail_callback(query, data)

    async def portfolio_callback(self, query):
        """Portfolio callback."""
        async for db in get_db_session():
            portfolio_service = PortfolioService(db)
            portfolios = await portfolio_service.list_portfolios(limit=10)

            keyboard = []
            for p in portfolios:
                keyboard.append([
                    InlineKeyboardButton(
                        f"{p.name} (₹{float(p.total_value):,.0f})",
                        callback_data=f"portfolio_{p.id}"
                    )
                ])
            keyboard.append([InlineKeyboardButton("« Back", callback_data="main_menu")])

            await query.edit_message_text(
                "📊 *Select Portfolio*",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
            break

    async def portfolio_detail_callback(self, query, data):
        """Portfolio detail callback."""
        portfolio_id = int(data.split("_")[1])

        async for db in get_db_session():
            portfolio_service = PortfolioService(db)
            portfolio = await portfolio_service.get_portfolio(portfolio_id)

            if not portfolio:
                await query.edit_message_text("Portfolio not found.")
                return

            positions_text = ""
            for pos in portfolio.positions:
                if pos.is_open:
                    positions_text += (
                        f"  {pos.symbol}: {float(pos.quantity):,.0f} @ "
                        f"₹{float(pos.avg_entry_price):,.2f} | "
                        f"P&L: ₹{float(pos.unrealized_pnl):+,.2f}\n"
                    )

            text = (
                f"📊 *{portfolio.name}*\n\n"
                f"Total Value: ₹{float(portfolio.total_value):,.2f}\n"
                f"Cash: ₹{float(portfolio.cash_balance):,.2f}\n"
                f"Invested: ₹{float(portfolio.invested_value):,.2f}\n"
                f"P&L: ₹{float(portfolio.total_pnl):+,.2f} ({portfolio.total_return_pct:+.2f}%)\n"
                f"Day P&L: ₹{float(portfolio.day_pnl):+,.2f} ({portfolio.day_return_pct:+.2f}%)\n\n"
                f"*Positions:*\n{positions_text or '  No open positions'}"
            )

            keyboard = [[InlineKeyboardButton("« Back", callback_data="portfolio_overview")]]
            await query.edit_message_text(
                text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
            break

    async def agents_callback(self, query):
        """Agents callback."""
        async for db in get_db_session():
            agent_manager = AgentManager(db)
            agents = await agent_manager.list_agents(limit=1000)

            keyboard = []
            for a in agents:
                status_emoji = {"idle": "🟢", "working": "🟡", "busy": "🟠", "offline": "🔴"}.get(a.status.value, "⚪")
                keyboard.append([
                    InlineKeyboardButton(
                        f"{status_emoji} {a.name} ({a.role.value})",
                        callback_data=f"agent_{a.id}"
                    )
                ])
            keyboard.append([InlineKeyboardButton("« Back", callback_data="main_menu")])

            await query.edit_message_text(
                "🤖 *Select Agent*",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
            break

    async def agent_detail_callback(self, query, data):
        """Agent detail callback."""
        agent_id = int(data.split("_")[1])

        async for db in get_db_session():
            agent_manager = AgentManager(db)
            agent = await agent_manager.get_agent(agent_id)

            if not agent:
                await query.edit_message_text("Agent not found.")
                return

            text = (
                f"🤖 *{agent.name}* (`{agent.agent_id}`)\n\n"
                f"Role: {agent.role.value}\n"
                f"Level: {agent.level}\n"
                f"Office: {agent.office.name if agent.office else 'N/A'}\n"
                f"Desk: {agent.desk.desk_number if agent.desk else 'N/A'}\n"
                f"Status: {agent.status.value}\n"
                f"Voting Weight: {agent.voting_weight}\n"
                f"Veto Power: {'Yes' if agent.veto_power else 'No'}\n"
                f"Performance: {agent.performance_score:.1f}%\n"
                f"Decisions: {agent.total_decisions} ({agent.correct_decisions} correct)\n"
                f"Consecutive Losses: {agent.consecutive_losses}\n"
                f"Risk Tolerance: {agent.risk_tolerance}\n"
                f"Horizon: {agent.investment_horizon_days} days"
            )

            keyboard = [[InlineKeyboardButton("« Back", callback_data="agent_status")]]
            await query.edit_message_text(
                text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
            break

    async def market_callback(self, query):
        """Market callback."""
        await query.edit_message_text(
            "📈 *Market Data*\n\nUse `/market <SYMBOL>` to get quotes.\n\n"
            "Popular symbols: RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("« Back", callback_data="main_menu")]]),
            parse_mode="Markdown"
        )

    async def orders_callback(self, query):
        """Orders callback."""
        # Create a mock update for orders_command
        class MockUpdate:
            def __init__(self, query):
                self.message = query.message
                self.effective_user = query.from_user

        await self.orders_command(MockUpdate(query), None)

    async def governance_callback(self, query):
        """Governance callback."""
        await query.edit_message_text(
            "🗳️ *Governance*\n\n"
            "Active deliberations and voting status.\n\n"
            "Use `/vote <id> <for|against>` to vote.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("« Back", callback_data="main_menu")]]),
            parse_mode="Markdown"
        )

    async def settings_callback(self, query):
        """Settings callback."""
        await query.edit_message_text(
            "⚙️ *Settings*\n\n"
            "Bot configuration options coming soon...",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("« Back", callback_data="main_menu")]]),
            parse_mode="Markdown"
        )

    def setup_handlers(self):
        """Setup bot handlers."""
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("portfolio", self.portfolio_command))
        self.application.add_handler(CommandHandler("agents", self.agents_command))
        self.application.add_handler(CommandHandler("market", self.market_command))
        self.application.add_handler(CommandHandler("orders", self.orders_command))
        self.application.add_handler(CommandHandler("signals", self.signals_command))
        self.application.add_handler(CommandHandler("vote", self.vote_command))
        self.application.add_handler(CommandHandler("status", self.status_command))
        self.application.add_handler(CallbackQueryHandler(self.callback_handler))

    async def initialize(self):
        """Initialize the bot."""
        if not settings.telegram_bot_token:
            logger.warning("Telegram bot token not configured")
            return

        self.application = Application.builder().token(settings.telegram_bot_token).build()
        self.setup_handlers()
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()
        logger.info("Telegram bot started")

    async def shutdown(self):
        """Shutdown the bot."""
        if self.application:
            await self.application.updater.stop()
            await self.application.stop()
            await self.application.shutdown()
            logger.info("Telegram bot stopped")


# Global bot instance
bot = InvestmentOfficeBot()
