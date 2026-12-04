"""Application configuration loaded from environment variables and .env."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration for the LanePulse backend."""

    APP_NAME: str = "LanePulse – Real-Time Vehicle Analytics Pipeline"
    APP_VERSION: str = "1.0.0"

    # Database (defaults to PostgreSQL; override in .env for local SQLite testing)
    DATABASE_URL: str = "postgresql+psycopg://lanepulse:lanepulse@localhost:5432/lanepulse"

    # Processing mode: DEMO or DEEPSTREAM
    PROCESSING_MODE: str = "DEMO"

    # API & CORS
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Asynchronous event worker
    WORKER_BATCH_SIZE: int = 25
    WORKER_POLL_INTERVAL: float = 0.25
    EVENT_QUEUE_MAXSIZE: int = 5000

    # Traffic density parameters
    DENSITY_WINDOW_MINUTES: int = 5
    DENSITY_LOW_MAX: int = 10
    DENSITY_MODERATE_MAX: int = 25

    # MediaMTX streaming URLs
    HLS_INPUT_URL: str = "http://localhost:8888/traffic_in/index.m3u8"
    HLS_ANNOTATED_URL: str = "http://localhost:8888/traffic_annotated/index.m3u8"
    RTSP_INPUT_URL: str = "rtsp://localhost:8554/traffic_in"
    RTSP_ANNOTATED_URL: str = "rtsp://localhost:8554/traffic_annotated"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
