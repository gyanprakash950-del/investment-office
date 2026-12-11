"""Telegram bot for the Investment Office system."""

import asyncio
import logging
from typing import Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from src.config.settings import get_settings
from src.bot.handlers import (
    portfolio_handler,
    positions_handler,
    orders_handler,
    trades_handler,
    agents_handler,
    research_handler,
    market_handler,
    settings_handler,
    help_handler,
)


logger = logging.getLogger(__name__)


class TelegramBot:
    """Telegram bot for interacting with the Investment Office."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.application: Optional[Application] = None
        self._chat_id = self.settings.api_keys.telegram_chat_id

    async def initialize(self) -> None:
        """Initialize the bot application."""
        token = self.settings.api_keys.telegram_bot_token
        if not token:
            raise ValueError("TELEGRAM_BOT_TOKEN not configured")

        self.application = Application.builder().token(token).build()

        # Register handlers
        self._register_handlers()

        # Start the bot
        await self.application.initialize()
        await self.application.start()

        logger.info("Telegram bot initialized")

    def _register_handlers(self) -> None:
        """Register command and callback handlers."""
        app = self.application

        # Command handlers
        app.add_handler(CommandHandler("start", help_handler.start))
        app.add_handler(CommandHandler("help", help_handler.help))
        app.add_handler(CommandHandler("portfolio", portfolio_handler.portfolio))
        app.add_handler(CommandHandler("positions", positions_handler.positions))
        app.add_handler(CommandHandler("orders", orders_handler.orders))
        app.add_handler(CommandHandler("trades", trades_handler.trades))
        app.add_handler(CommandHandler("agents", agents_handler.agents))
        app.add_handler(CommandHandler("research", research_handler.research))
        app.add_handler(CommandHandler("market", market_handler.market))
        app.add_handler(CommandHandler("settings", settings_handler.settings))

        # Callback query handlers (for inline keyboards)
        app.add_handler(CallbackQueryHandler(self._handle_callback))

        # Message handler for text messages
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_message))

    async def _handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle inline keyboard callbacks."""
        query = update.callback_query
        await query.answer()

        data = query.data
        if data.startswith("portfolio_"):
            await portfolio_handler.handle_callback(query, context)
        elif data.startswith("positions_"):
            await positions_handler.handle_callback(query, context)
        elif data.startswith("orders_"):
            await orders_handler.handle_callback(query, context)
        elif data.startswith("trades_"):
            await trades_handler.handle_callback(query, context)
        elif data.startswith("agents_"):
            await agents_handler.handle_callback(query, context)
        elif data.startswith("research_"):
            await research_handler.handle_callback(query, context)
        elif data.startswith("market_"):
            await market_handler.handle_callback(query, context)
        elif data.startswith("settings_"):
            await settings_handler.handle_callback(query, context)
        elif data == "help":
            await help_handler.help(update, context)

    async def _handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle text messages."""
        # Could implement natural language queries here
        await update.message.reply_text(
            "I didn't understand that. Use /help to see available commands."
        )

    async def send_message(self, text: str, chat_id: Optional[str] = None) -> None:
        """Send a message to the configured chat."""
        if not self.application:
            return

        target_chat = chat_id or self._chat_id
        if target_chat:
            await self.application.bot.send_message(chat_id=target_chat, text=text, parse_mode="HTML")

    async def send_alert(self, alert_type: str, message: str) -> None:
        """Send an alert message."""
        emoji_map = {
            "trade": "📈",
            "risk": "⚠️",
            "news": "📰",
            "agent": "🤖",
            "error": "❌",
            "info": "ℹ️",
        }
        emoji = emoji_map.get(alert_type, "🔔")
        await self.send_message(f"{emoji} <b>{alert_type.upper()}</b>\n{message}")

    async def shutdown(self) -> None:
        """Shutdown the bot."""
        if self.application:
            await self.application.stop()
            await self.application.shutdown()


# Global bot instance
bot = TelegramBot()


async def main() -> None:
    """Main entry point for running the bot."""
    await bot.initialize()

    # Keep running
    try:
        await asyncio.Event().wait()
    except KeyboardInterrupt:
        await bot.shutdown()


if __name__ == "__main__":
    asyncio.run(main())