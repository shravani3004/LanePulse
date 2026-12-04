"""FastAPI application entrypoint for LanePulse."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routes import analytics, events, health
from app.services.event_worker import event_worker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and manage background event worker lifecycle."""
    init_db()
    event_worker.start()
    try:
        yield
    finally:
        event_worker.stop()


def create_app() -> FastAPI:
    """Application factory creating the configured FastAPI instance."""
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="REST API and asynchronous event pipeline for LanePulse vehicle analytics.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(events.router)
    app.include_router(analytics.router)

    @app.get("/")
    def root() -> dict:
        return {
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "processing_mode": settings.PROCESSING_MODE,
            "docs_url": "/docs",
            "health_url": "/api/health",
        }

    return app


app = create_app()
