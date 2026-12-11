"""Telegram bot command handlers."""

import json
from typing import Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from src.config.settings import get_settings
from src.data.repository import (
    PortfolioRepository,
    PositionRepository,
    OrderRepository,
    TradeRepository,
    QuoteRepository,
    SymbolRepository,
    AgentRepository,
)
from src.models.portfolio import PortfolioSnapshot
from src.models.position import Position, PositionStatus
from src.models.order import Order, OrderStatus
from src.models.trade import Trade
from src.models.quote import Quote, QuoteType
from src.models.symbol import Symbol
from src.models.agent import AgentDecision, AgentMessage, Agent
from src.models.research import ResearchReport
from src.models.news import NewsItem
from src.models.macro import MacroIndicator
from sqlalchemy import select, desc


async def get_db():
    """Get database session."""
    from sqlalchemy.ext.asyncio import create_async_session
    from src.config.settings import get_settings
    settings = get_settings()
    engine = create_async_session(settings.database.url)
    async with engine() as session:
        yield session


# ========== Help Handler ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Start command - show welcome message."""
    welcome = (
        "🏦 <b>Welcome to Investment Office Bot</b>\n\n"
        "Your personal investment research & paper trading assistant.\n\n"
        "Available commands:\n"
        "/portfolio - Portfolio summary\n"
        "/positions - Current positions\n"
        "/orders - Pending orders\n"
        "/trades - Recent trades\n"
        "/agents - Agent status & decisions\n"
        "/research - Research reports\n"
        "/market - Market data & news\n"
        "/settings - Bot settings\n"
        "/help - Show this help"
    )
    await update.message.reply_text(welcome, parse_mode="HTML")


async def help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Help command."""
    await start(update, context)


# ========== Portfolio Handler ==========

async def portfolio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Portfolio summary command."""
    async for db in get_db():
        repo = PortfolioRepository(db)
        snapshot = await repo.find_latest(1)

        if not snapshot:
            await update.message.reply_text("No portfolio data available yet.")
            return

        text = (
            f"📊 <b>Portfolio Summary</b>\n\n"
            f"💰 Total Value: ₹{snapshot.total_value:,.2f}\n"
            f"💵 Cash: ₹{snapshot.cash_balance:,.2f} ({snapshot.cash_pct:.1f}%)\n"
            f"📈 Invested: ₹{snapshot.invested_value:,.2f}\n\n"
            f"📊 P&L:\n"
            f"   Unrealized: ₹{snapshot.unrealized_pnl:,.2f}\n"
            f"   Realized: ₹{snapshot.realized_pnl:,.2f}\n"
            f"   Total: ₹{snapshot.total_pnl:,.2f} ({snapshot.total_pnl_pct:.2f}%)\n\n"
            f"📍 Positions: {snapshot.total_positions} "
            f"(Long: {snapshot.long_positions}, Short: {snapshot.short_positions})"
        )

        if snapshot.var_95:
            text += f"\n\n⚠️ Risk:\n   VaR 95%: ₹{snapshot.var_95:,.2f}"
            if snapshot.max_drawdown:
                text += f"\n   Max DD: {snapshot.max_drawdown:.2f}%"
            if snapshot.sharpe_ratio:
                text += f"\n   Sharpe: {snapshot.sharpe_ratio:.2f}"

        keyboard = [
            [InlineKeyboardButton("📈 Positions", callback_data="portfolio_positions"),
             InlineKeyboardButton("📊 Performance", callback_data="portfolio_performance")],
            [InlineKeyboardButton("🔄 Refresh", callback_data="portfolio_refresh")],
        ]
        await update.message.reply_text(
            text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def handle_portfolio_callback(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle portfolio callback queries."""
    data = query.data

    if data == "portfolio_positions":
        await positions(query, context)
    elif data == "portfolio_performance":
        async for db in get_db():
            repo = PortfolioRepository(db)
            metrics = await repo.get_performance_metrics(1, 30)
            text = (
                f"📈 <b>30-Day Performance</b>\n\n"
                f"Total Return: {metrics.get('total_return', 0):.2%}\n"
                f"Annualized: {metrics.get('annualized_return', 0):.2%}\n"
                f"Volatility: {metrics.get('volatility', 0):.2%}\n"
                f"Sharpe Ratio: {metrics.get('sharpe_ratio', 0):.2f}\n"
                f"Max Drawdown: {metrics.get('max_drawdown', 0):.2%}"
            )
            await query.edit_message_text(text, parse_mode="HTML")
    elif data == "portfolio_refresh":
        await portfolio(query, context)


# ========== Positions Handler ==========

async def positions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Positions command."""
    async for db in get_db():
        repo = PositionRepository(db)
        positions = await repo.find_open_positions(1)

        if not positions:
            await update.message.reply_text("No open positions.")
            return

        text = "📍 <b>Open Positions</b>\n\n"
        for pos in positions[:10]:  # Limit to 10
            symbol = pos.symbol.symbol if pos.symbol else "Unknown"
            name = pos.symbol.name if pos.symbol else ""
            qty = float(pos.quantity)
            entry = float(pos.avg_entry_price)
            current = float(pos.current_price) if pos.current_price else entry
            mkt_val = qty * current
            unrealized = float(pos.unrealized_pnl)
            pnl_pct = (unrealized / float(pos.total_cost) * 100) if pos.total_cost > 0 else 0

            pnl_emoji = "🟢" if unrealized >= 0 else "🔴"
            text += (
                f"{pnl_emoji} <b>{symbol}</b> ({name})\n"
                f"   {qty:,.0f} @ ₹{entry:.2f} → ₹{current:.2f}\n"
                f"   Value: ₹{mkt_val:,.2f} | P&L: ₹{unrealized:,.2f} ({pnl_pct:+.2f}%)\n\n"
            )

        keyboard = [
            [InlineKeyboardButton("🔄 Refresh", callback_data="positions_refresh")],
        ]
        if hasattr(update, 'message') and update.message:
            await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_positions_callback(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle positions callback."""
    if query.data == "positions_refresh":
        await positions(query, context)


# ========== Orders Handler ==========

async def orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Orders command."""
    async for db in get_db():
        repo = OrderRepository(db)
        orders = await repo.find_pending(1)

        if not orders:
            await update.message.reply_text("No pending orders.")
            return

        text = "📋 <b>Pending Orders</b>\n\n"
        for o in orders[:10]:
            symbol = o.symbol.symbol if o.symbol else "Unknown"
            side_emoji = "🟢" if o.side.value == "buy" else "🔴"
            text += (
                f"{side_emoji} <b>{symbol}</b> {o.side.value.upper()}\n"
                f"   Type: {o.order_type.value} | Status: {o.status.value}\n"
                f"   Qty: {float(o.filled_quantity):,.0f}/{float(o.quantity):,.0f}"
            )
            if o.limit_price:
                text += f" @ ₹{float(o.limit_price):.2f}"
            text += "\n\n"

        keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data="orders_refresh")]]
        if hasattr(update, 'message') and update.message:
            await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_orders_callback(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    if query.data == "orders_refresh":
        await orders(query, context)


# ========== Trades Handler ==========

async def trades(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Trades command."""
    from datetime import datetime, timedelta
    async for db in get_db():
        repo = TradeRepository(db)
        end = datetime.utcnow()
        start = end - timedelta(days=7)
        trades = await repo.find_by_portfolio_date_range(1, start, end)

        if not trades:
            await update.message.reply_text("No trades in the last 7 days.")
            return

        text = "📈 <b>Recent Trades (7 days)</b>\n\n"
        for t in trades[:10]:
            symbol = t.symbol.symbol if t.symbol else "Unknown"
            side_emoji = "🟢" if t.side.value == "buy" else "🔴"
            text += (
                f"{side_emoji} <b>{symbol}</b> {t.side.value.upper()}\n"
                f"   {float(t.quantity):,.0f} @ ₹{float(t.price):.2f}\n"
                f"   Value: ₹{float(t.gross_value):,.2f} | Costs: ₹{float(t.total_costs):,.2f}\n"
                f"   {t.executed_at.strftime('%Y-%m-%d %H:%M')}\n\n"
            )

        keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data="trades_refresh")]]
        if hasattr(update, 'message') and update.message:
            await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_trades_callback(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    if query.data == "trades_refresh":
        await trades(query, context)


# ========== Agents Handler ==========

async def agents(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Agents command - show agent status and recent decisions."""
    from datetime import datetime, timedelta
    async for db in get_db():
        repo = AgentRepository(db)
        agents = await repo.find_active()

        text = "🤖 <b>Agent Status</b>\n\n"
        for a in agents:
            status_emoji = "🟢" if a.is_active else "🔴"
            text += (
                f"{status_emoji} <b>{a.name}</b> ({a.role.value})\n"
                f"   Level: {a.hierarchy_level} | Weight: {a.voting_weight} | Veto: {'Yes' if a.veto_power else 'No'}\n\n"
            )

        # Recent decisions
        result = await db.execute(
            select(AgentDecision)
            .order_by(desc(AgentDecision.created_at))
            .limit(5)
        )
        decisions = result.scalars().all()

        if decisions:
            text += "\n📋 <b>Recent Decisions</b>\n"
            for d in decisions:
                text += f"   • {d.agent_id}: {d.decision_type} ({d.status.value})\n"

        keyboard = [
            [InlineKeyboardButton("📋 Decisions", callback_data="agents_decisions"),
             InlineKeyboardButton("💬 Messages", callback_data="agents_messages")],
        ]
        if hasattr(update, 'message') and update.message:
            await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_agents_callback(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    data = query.data

    if data == "agents_decisions":
        async for db in get_db():
            result = await db.execute(
                select(AgentDecision)
                .order_by(desc(AgentDecision.created_at))
                .limit(10)
            )
            decisions = result.scalars().all()

            text = "📋 <b>Recent Agent Decisions</b>\n\n"
            import json
            for d in decisions:
                decision = json.loads(d.decision)
                text += (
                    f"🤖 <b>{d.agent_id}</b> ({d.agent_role.value})\n"
                    f"   Type: {d.decision_type} | Status: {d.status.value}\n"
                    f"   Confidence: {d.confidence:.0%}\n"
                    f"   Action: {decision.get('action', 'N/A')}\n\n"
                )
            await query.edit_message_text(text, parse_mode="HTML")

    elif data == "agents_messages":
        async for db in get_db():
            result = await db.execute(
                select(AgentMessage)
                .order_by(desc(AgentMessage.created_at))
                .limit(10)
            )
            messages = result.scalars().all()

            text = "💬 <b>Recent Agent Messages</b>\n\n"
            import json
            for m in messages:
                content = json.loads(m.content)
                text += (
                    f"📨 {m.sender_id} → {m.recipient_id}\n"
                    f"   Type: {m.message_type.value}\n"
                    f"   {content.get('reason', content.get('action', 'N/A'))}\n\n"
                )
            await query.edit_message_text(text, parse_mode="HTML")


# ========== Research Handler ==========

async def research(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Research command."""
    async for db in get_db():
        result = await db.execute(
            select(ResearchReport)
            .where(ResearchReport.is_published == True)
            .order_by(desc(ResearchReport.created_at))
            .limit(10)
        )
        reports = result.scalars().all()

        if not reports:
            await update.message.reply_text("No published research reports.")
            return

        text = "📚 <b>Research Reports</b>\n\n"
        for r in reports:
            rating_emoji = {
                "strong_buy": "🟢🟢",
                "buy": "🟢",
                "hold": "🟡",
                "sell": "🔴",
                "strong_sell": "🔴🔴",
            }.get(r.rating.value, "⚪")

            text += (
                f"{rating_emoji} <b>{r.title}</b>\n"
                f"   Type: {r.report_type.value} | Rating: {r.rating.value.upper()}\n"
            )
            if r.target_price and r.current_price:
                text += f"   Target: ₹{r.target_price:.2f} (Current: ₹{r.current_price:.2f})\n"
            text += f"   By: {r.author_id}\n\n"

        keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data="research_refresh")]]
        if hasattr(update, 'message') and update.message:
            await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_research_callback(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    if query.data == "research_refresh":
        await research(query, context)


# ========== Market Handler ==========

async def market(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Market command - quotes, news, macro."""
    from datetime import datetime, timedelta

    keyboard = [
        [InlineKeyboardButton("📊 Quotes", callback_data="market_quotes"),
         InlineKeyboardButton("📰 News", callback_data="market_news")],
        [InlineKeyboardButton("📈 Macro", callback_data="market_macro")],
    ]

    text = "📈 <b>Market Data</b>\nSelect an option:"
    if hasattr(update, 'message') and update.message:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_market_callback(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    data = query.data

    if data == "market_quotes":
        async for db in get_db():
            quote_repo = QuoteRepository(db)
            # Get latest quotes for top symbols
            result = await db.execute(
                select(Symbol).where(Symbol.is_active == True).limit(10)
            )
            symbols = result.scalars().all()

            text = "📊 <b>Market Quotes</b>\n\n"
            for sym in symbols:
                quote = await quote_repo.find_latest(sym.id)
                if quote and quote.last:
                    change_emoji = "🟢" if (quote.change or 0) >= 0 else "🔴"
                    text += (
                        f"{change_emoji} <b>{sym.symbol}</b>: ₹{float(quote.last):.2f}"
                    )
                    if quote.change:
                        text += f" ({quote.change:+.2f}, {quote.change_pct:+.2f}%)"
                    text += "\n"

            await query.edit_message_text(text, parse_mode="HTML")

    elif data == "market_news":
        async for db in get_db():
            result = await db.execute(
                select(NewsItem)
                .where(NewsItem.published_at >= datetime.utcnow() - timedelta(hours=24))
                .order_by(desc(NewsItem.published_at))
                .limit(10)
            )
            news = result.scalars().all()

            text = "📰 <b>Latest News (24h)</b>\n\n"
            for n in news:
                sentiment_emoji = {
                    "very_positive": "🟢🟢",
                    "positive": "🟢",
                    "neutral": "⚪",
                    "negative": "🔴",
                    "very_negative": "🔴🔴",
                }.get(n.sentiment.value, "⚪")
                text += f"{sentiment_emoji} {n.title[:80]}...\n   {n.source} | {n.published_at.strftime('%H:%M')}\n\n"

            await query.edit_message_text(text, parse_mode="HTML")

    elif data == "market_macro":
        async for db in get_db():
            result = await db.execute(
                select(MacroIndicator)
                .where(MacroIndicator.country == "IN")
                .order_by(desc(MacroIndicator.period_end))
                .limit(10)
            )
            indicators = result.scalars().all()

            text = "📈 <b>Macro Indicators (India)</b>\n\n"
            for i in indicators:
                text += (
                    f"📊 <b>{i.name}</b> ({i.code})\n"
                    f"   Value: {float(i.value):.2f} {i.unit}"
                )
                if i.change_pct:
                    text += f" | Change: {float(i.change_pct):+.2f}%"
                text += f"\n   Period: {i.period_end}\n\n"

            await query.edit_message_text(text, parse_mode="HTML")


# ========== Settings Handler ==========

async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Settings command."""
    text = (
        "⚙️ <b>Settings</b>\n\n"
        "Configure bot preferences:\n\n"
        "• Alert preferences\n"
        "• Notification settings\n"
        "• Portfolio view options\n\n"
        "Use the web dashboard for full configuration."
    )
    keyboard = [
        [InlineKeyboardButton("🌐 Open Dashboard", url="http://localhost:8000")],
    ]
    if hasattr(update, 'message') and update.message:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_settings_callback(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    pass


# Export handlers
__all__ = [
    "start", "help",
    "portfolio", "handle_portfolio_callback",
    "positions", "handle_positions_callback",
    "orders", "handle_orders_callback",
    "trades", "handle_trades_callback",
    "agents", "handle_agents_callback",
    "research", "handle_research_callback",
    "market", "handle_market_callback",
    "settings", "handle_settings_callback",
]