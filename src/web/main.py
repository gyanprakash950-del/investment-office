"""FastAPI application for the Investment Office web dashboard."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Dict, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.config.settings import get_settings
from src.web.api import router as api_router
from src.web.websocket import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    settings = get_settings()
    print(f"Starting Investment Office Dashboard in {settings.environment} mode")

    yield

    # Shutdown
    print("Shutting down Investment Office Dashboard")


def create_app(
    trading_engine: Optional[object] = None,
    agents: Optional[Dict] = None,
    data_providers: Optional[Dict] = None,
) -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="Investment Office Dashboard",
        description="Personal investment research & paper trading system",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Store components in app state for access in routes
    if trading_engine:
        app.state.trading_engine = trading_engine
    if agents:
        app.state.agents = agents
    if data_providers:
        app.state.data_providers = data_providers

    # CORS middleware - restricted to specific methods/headers for security
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Requested-With", "Accept"],
    )

    # Include routers
    app.include_router(api_router, prefix="/api")
    app.include_router(ws_router)

    # Health check
    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "service": "investment-office-dashboard"}

    # Mount static files for React build (production)
    try:
        app.mount("/", StaticFiles(directory="web/dist", html=True), name="static")
    except RuntimeError:
        pass  # Directory doesn't exist in development

    return app


app = create_app()