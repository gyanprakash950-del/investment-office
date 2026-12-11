"""FastAPI application for the Investment Office web dashboard."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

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


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="Investment Office Dashboard",
        description="Personal investment research & paper trading system",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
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