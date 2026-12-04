"""Vehicle event ingestion, retrieval, filtering, and DEMO simulation endpoints."""

from datetime import date, datetime, timedelta, timezone
import math
import queue
import random
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import VehicleEvent
from app.schemas import (
    ALLOWED_CLASSES,
    ALLOWED_COLORS,
    ALLOWED_DIRECTIONS,
    EventIngestResponse,
    PaginatedEventsResponse,
    VehicleEventCreate,
    VehicleEventOut,
)
from app.services.analytics_service import apply_event_filters
from app.services.event_worker import event_worker

router = APIRouter(prefix="/api", tags=["Events"])


@router.post(
    "/events",
    response_model=EventIngestResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def ingest_event(payload: VehicleEventCreate) -> EventIngestResponse:
    """Queue a vehicle line-crossing event for asynchronous persistence."""
    try:
        queued, duplicate_skipped, event_key = event_worker.enqueue(payload)
    except queue.Full:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Event ingestion queue is full. Please retry shortly.",
        )

    if duplicate_skipped:
        return EventIngestResponse(
            status="duplicate_skipped",
            queued=False,
            duplicate_skipped=True,
            event_key=event_key,
            queue_size=event_worker.queue_size,
            message="Duplicate crossing event ignored.",
        )

    return EventIngestResponse(
        status="accepted",
        queued=queued,
        duplicate_skipped=False,
        event_key=event_key,
        queue_size=event_worker.queue_size,
        message="Event queued for asynchronous persistence.",
    )


@router.get("/events", response_model=PaginatedEventsResponse)
def list_events(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    camera_id: Optional[str] = Query(default=None),
    lane_id: Optional[str] = Query(default=None),
    direction: Optional[str] = Query(default=None),
    vehicle_class: Optional[str] = Query(default=None),
    vehicle_color: Optional[str] = Query(default=None),
    processing_mode: Optional[str] = Query(default=None),
    target_date: Optional[date] = Query(default=None, alias="date"),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
) -> PaginatedEventsResponse:
    """Retrieve paginated vehicle crossing events with optional filters."""
    try:
        query = apply_event_filters(
            db.query(VehicleEvent),
            camera_id=camera_id,
            lane_id=lane_id,
            direction=direction,
            vehicle_class=vehicle_class,
            vehicle_color=vehicle_color,
            processing_mode=processing_mode,
            target_date=target_date,
            date_from=date_from,
            date_to=date_to,
        )
        total = query.count()
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        items = (
            query.order_by(VehicleEvent.crossing_timestamp.desc(), VehicleEvent.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return PaginatedEventsResponse(
            items=[VehicleEventOut.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error while querying events: {exc}",
        )


@router.get("/events/recent", response_model=list[VehicleEventOut])
def get_recent_events(
    limit: int = Query(default=15, ge=1, le=100),
    camera_id: Optional[str] = Query(default=None),
    lane_id: Optional[str] = Query(default=None),
    direction: Optional[str] = Query(default=None),
    vehicle_class: Optional[str] = Query(default=None),
    vehicle_color: Optional[str] = Query(default=None),
    target_date: Optional[date] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
) -> list[VehicleEventOut]:
    """Return the most recent vehicle crossing events."""
    try:
        query = apply_event_filters(
            db.query(VehicleEvent),
            camera_id=camera_id,
            lane_id=lane_id,
            direction=direction,
            vehicle_class=vehicle_class,
            vehicle_color=vehicle_color,
            target_date=target_date,
        )
        rows = (
            query.order_by(VehicleEvent.crossing_timestamp.desc(), VehicleEvent.id.desc())
            .limit(limit)
            .all()
        )
        return [VehicleEventOut.model_validate(row) for row in rows]
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error while fetching recent events: {exc}",
        )


@router.post("/demo/simulate", status_code=status.HTTP_202_ACCEPTED)
def simulate_demo_events(
    count: int = Query(default=12, ge=1, le=100),
    camera_id: str = Query(default="CAM-01"),
) -> dict:
    """Generate explicitly labelled DEMO events for dashboard testing (DEMO mode only)."""
    settings = get_settings()
    if settings.PROCESSING_MODE.upper() != "DEMO":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo event simulation is disabled when PROCESSING_MODE is DEEPSTREAM.",
        )

    session_tag = f"demo-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc)
    queued_count = 0
    lanes = ["LANE-01", "LANE-02"]
    class_weights = [0.64, 0.10, 0.14, 0.12]
    color_weights = [0.26, 0.20, 0.16, 0.14, 0.10, 0.09, 0.05]

    for idx in range(count):
        # Spread timestamps across recent hours + last few minutes for hourly & density charts
        if idx < max(3, count // 3):
            offset = timedelta(seconds=random.randint(5, 180))
        else:
            offset = timedelta(hours=random.randint(0, 6), minutes=random.randint(0, 59))

        payload = VehicleEventCreate(
            vehicle_id=str(1000 + random.randint(1, 8999)),
            session_id=session_tag,
            camera_id=camera_id if idx % 3 != 0 else "CAM-02",
            lane_id=random.choice(lanes),
            vehicle_class=random.choices(ALLOWED_CLASSES, weights=class_weights, k=1)[0],
            vehicle_color=random.choices(ALLOWED_COLORS, weights=color_weights, k=1)[0],
            direction=random.choice(ALLOWED_DIRECTIONS),
            confidence=round(random.uniform(0.78, 0.98), 2),
            crossing_timestamp=now - offset,
            processing_mode="DEMO",
        )
        queued, _, _ = event_worker.enqueue(payload)
        if queued:
            queued_count += 1

    event_worker.flush(timeout=2.0)
    return {
        "status": "ok",
        "processing_mode": "DEMO",
        "generated": queued_count,
        "message": f"Queued and persisted {queued_count} DEMO demonstration events.",
    }
