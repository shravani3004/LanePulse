"""Health check and pipeline telemetry endpoints."""

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.config import get_settings
from app.database import check_db_connection
from app.schemas import HealthResponse
from app.services.event_worker import event_worker

router = APIRouter(prefix="/api", tags=["Health"])


class PipelineTelemetryUpdate(BaseModel):
    """Optional heartbeat from DeepStream/video pipeline reporting live FPS."""

    fps: Optional[float] = Field(default=None, ge=0.0, le=1000.0)


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Report backend, database, worker queue, and streaming status."""
    settings = get_settings()
    db_ok, dialect = check_db_connection()
    status = "healthy" if (db_ok and event_worker.is_running) else "degraded"

    return HealthResponse(
        status=status,
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        processing_mode=settings.PROCESSING_MODE.upper(),
        database_connected=db_ok,
        database_dialect=dialect,
        queue_size=event_worker.queue_size,
        queue_capacity=event_worker.queue_capacity,
        worker_running=event_worker.is_running,
        total_processed_by_worker=event_worker.total_processed,
        total_duplicates_skipped=event_worker.total_duplicates_skipped,
        total_errors=event_worker.total_errors,
        last_event_time=event_worker.last_event_time,
        pipeline_fps=event_worker.pipeline_fps,
        stream_urls={
            "hls_input": settings.HLS_INPUT_URL,
            "hls_annotated": settings.HLS_ANNOTATED_URL,
            "rtsp_input": settings.RTSP_INPUT_URL,
            "rtsp_annotated": settings.RTSP_ANNOTATED_URL,
        },
    )


@router.post("/pipeline/telemetry")
def update_pipeline_telemetry(payload: PipelineTelemetryUpdate) -> dict:
    """Update live pipeline FPS telemetry reported by the vision process."""
    event_worker.update_pipeline_fps(payload.fps)
    return {"status": "ok", "pipeline_fps": event_worker.pipeline_fps}
