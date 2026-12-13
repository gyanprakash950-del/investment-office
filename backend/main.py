"""FastAPI application factory."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api.routes import (
    agents,
    audit,
    auth,
    config,
    governance,
    market,
    portfolios,
    strategies,
    trading,
)
from app.core.config import settings
from app.core.database import close_db, get_db, get_session_factory, init_db
from app.services.agent_manager import AgentManager
from app.services.market_data import MarketDataService
from app.services.scheduler import scheduler_manager, setup_default_tasks
from app.services.trading import TradingService
from app.telegram.bot import bot as telegram_bot
from app.ws.server import manager as ws_manager

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Investment Office API...")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Get session factory for scheduler
    session_factory = get_session_factory()

    # Initialize default system configs
    async with get_db() as session:
        from app.services.config import ConfigService
        config_service = ConfigService(session)
        await config_service.initialize_defaults()
    logger.info("Default configurations initialized")

    # Initialize default agents and get agent manager
    agent_manager = None
    async with get_db() as session:
        agent_manager = AgentManager(session)
        await agent_manager.initialize_default_agents()
    logger.info("Default agents initialized")

    # Initialize services for scheduler
    market_data_service = None
    trading_service = None
    async with get_db() as session:
        market_data_service = MarketDataService(session)
        trading_service = TradingService(session)

    # Setup and start scheduler
    setup_default_tasks(
        market_data_service=market_data_service,
        trading_service=trading_service,
        agent_manager=agent_manager,
        bot=telegram_bot,
        session_factory=session_factory,
    )
    scheduler_manager.start()
    logger.info("Market hours scheduler started")

    # Start Telegram bot
    await telegram_bot.initialize()
    logger.info("Telegram bot started")

    logger.info("Investment Office API started successfully")

    yield

    # Shutdown
    logger.info("Shutting down Investment Office API...")

    # Stop scheduler
    scheduler_manager.shutdown(wait=True)
    logger.info("Scheduler stopped")

    await telegram_bot.shutdown()
    logger.info("Telegram bot stopped")

    await close_db()
    logger.info("Database closed")

    logger.info("Investment Office API shutdown complete")


def create_app() -> FastAPI:
    """Create FastAPI application."""
    # Rate limiter
    limiter = Limiter(key_func=get_remote_address)

    app = FastAPI(
        title="Investment Office API",
        description="Full-stack investment office simulation with 13 specialized agents",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
    )

    # Rate limiter
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # CORS middleware - secure configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
    )

    # Exception handlers
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        logger.exception("Unhandled exception")
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    # Health check
    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "service": "investment-office",
            "version": "1.0.0",
        }

    @app.get("/")
    async def root():
        return {
            "service": "Investment Office API",
            "version": "1.0.0",
            "docs": "/docs",
            "health": "/health",
            "websocket": "/ws",
        }

    # Include API routes
    app.include_router(auth.router)  # Auth first - no auth required
    app.include_router(agents.router)
    app.include_router(portfolios.router)
    app.include_router(trading.router)
    app.include_router(market.router)
    app.include_router(governance.router)
    app.include_router(audit.router)
    app.include_router(config.router)
    app.include_router(strategies.router)

    # Mount static files for React build (production) - AFTER API routes
    # NOTE: For production, frontend is served by Vercel, backend by Render
    # This mount is only for local development when building frontend
    # frontend_dist = os.path.join(os.path.dirname(__file__), "..", "web", "dist")
    # if os.path.exists(frontend_dist):
    #     app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="static")

    # WebSocket endpoint with JWT authentication
    @app.websocket("/ws")
    async def websocket_endpoint(websocket):
        from app.core.database import get_db
        from app.ws.server import WSEventHandler

        # Extract token from query params
        token = websocket.query_params.get("token")
        user = None
        if token:
            # Manually validate token
            from app.core.auth import decode_access_token
            try:
                payload = decode_access_token(token)
                user = payload.get("sub")
            except Exception:
                pass

        # Require authentication for WebSocket
        if not user:
            await websocket.close(code=4001, reason="Authentication required")
            return

        # Accept connection
        await ws_manager.connect(websocket, ["general"])

        # Get database session
        async with get_db() as db:
            handler = WSEventHandler(db)

            try:
                while True:
                    # Receive message
                    data = await websocket.receive_json()
                    await handler.handle_message(websocket, data)
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
            finally:
                ws_manager.disconnect(websocket)

    # WebSocket with channels and JWT authentication
    @app.websocket("/ws/{channels}")
    async def websocket_channels(websocket, channels: str):
        from app.core.auth import decode_access_token
        from app.core.database import get_db
        from app.ws.server import WSEventHandler

        # Extract token from query params
        token = websocket.query_params.get("token")
        user = None
        if token:
            try:
                payload = decode_access_token(token)
                user = payload.get("sub")
            except Exception:
                pass

        # Require authentication for WebSocket
        if not user:
            await websocket.close(code=4001, reason="Authentication required")
            return

        channel_list = channels.split(",")
        await ws_manager.connect(websocket, channel_list)

        async with get_db() as db:
            handler = WSEventHandler(db)

            try:
                while True:
                    data = await websocket.receive_json()
                    await handler.handle_message(websocket, data)
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
            finally:
                ws_manager.disconnect(websocket)

    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
