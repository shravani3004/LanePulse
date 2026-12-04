"""Analytics aggregation and CSV export API routes."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import VehicleEvent
from app.schemas import (
    AnalyticsSummaryResponse,
    CategoryCount,
    HourlyTrafficPoint,
    TrafficDensityResponse,
)
from app.services.analytics_service import (
    apply_event_filters,
    export_events_to_csv,
    get_distribution,
    get_hourly_traffic,
    get_summary_metrics,
    get_traffic_density,
)

router = APIRouter(prefix="/api", tags=["Analytics"])


@router.get("/analytics/summary", response_model=AnalyticsSummaryResponse)
def analytics_summary(
    camera_id: Optional[str] = Query(default=None),
    lane_id: Optional[str] = Query(default=None),
    target_date: Optional[date] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
) -> AnalyticsSummaryResponse:
    """Return high-level traffic counts, IN/OUT flow, busiest lane, and peak hour."""
    try:
        return get_summary_metrics(db, camera_id=camera_id, lane_id=lane_id, target_date=target_date)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error computing summary: {exc}",
        )


@router.get("/analytics/directions", response_model=list[CategoryCount])
def analytics_directions(
    camera_id: Optional[str] = Query(default=None),
    lane_id: Optional[str] = Query(default=None),
    target_date: Optional[date] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
) -> list[CategoryCount]:
    """Return IN vs OUT vehicle direction distribution."""
    try:
        return get_distribution(db, "direction", camera_id=camera_id, lane_id=lane_id, target_date=target_date)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error computing direction analytics: {exc}",
        )


@router.get("/analytics/colors", response_model=list[CategoryCount])
def analytics_colors(
    camera_id: Optional[str] = Query(default=None),
    lane_id: Optional[str] = Query(default=None),
    target_date: Optional[date] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
) -> list[CategoryCount]:
    """Return vehicle colour distribution."""
    try:
        return get_distribution(db, "vehicle_color", camera_id=camera_id, lane_id=lane_id, target_date=target_date)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error computing colour analytics: {exc}",
        )


@router.get("/analytics/classes", response_model=list[CategoryCount])
def analytics_classes(
    camera_id: Optional[str] = Query(default=None),
    lane_id: Optional[str] = Query(default=None),
    target_date: Optional[date] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
) -> list[CategoryCount]:
    """Return vehicle class distribution."""
    try:
        return get_distribution(db, "vehicle_class", camera_id=camera_id, lane_id=lane_id, target_date=target_date)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error computing class analytics: {exc}",
        )


@router.get("/analytics/lanes", response_model=list[CategoryCount])
def analytics_lanes(
    camera_id: Optional[str] = Query(default=None),
    target_date: Optional[date] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
) -> list[CategoryCount]:
    """Return lane-wise vehicle distribution."""
    try:
        return get_distribution(db, "lane_id", camera_id=camera_id, target_date=target_date)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error computing lane analytics: {exc}",
        )


@router.get("/analytics/hourly", response_model=list[HourlyTrafficPoint])
def analytics_hourly(
    camera_id: Optional[str] = Query(default=None),
    lane_id: Optional[str] = Query(default=None),
    target_date: Optional[date] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
) -> list[HourlyTrafficPoint]:
    """Return hourly IN/OUT/total traffic volume."""
    try:
        return get_hourly_traffic(db, camera_id=camera_id, lane_id=lane_id, target_date=target_date)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error computing hourly analytics: {exc}",
        )


@router.get("/analytics/density", response_model=TrafficDensityResponse)
def analytics_density(
    camera_id: Optional[str] = Query(default=None),
    lane_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> TrafficDensityResponse:
    """Return current traffic density indicator with transparent formula explanation."""
    try:
        return get_traffic_density(db, camera_id=camera_id, lane_id=lane_id)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error computing traffic density: {exc}",
        )


@router.get("/analytics/cameras")
def list_cameras_and_lanes(db: Session = Depends(get_db)) -> dict:
    """Return known camera IDs and lane IDs for dashboard selectors."""
    try:
        cam_rows = db.query(VehicleEvent.camera_id).distinct().all()
        lane_rows = db.query(VehicleEvent.lane_id).distinct().all()
        cameras = sorted({row[0] for row in cam_rows} | {"CAM-01", "CAM-02"})
        lanes = sorted({row[0] for row in lane_rows} | {"LANE-01", "LANE-02"})
        return {"cameras": cameras, "lanes": lanes}
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error fetching camera metadata: {exc}",
        )


@router.get("/export/csv")
def export_csv(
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
) -> StreamingResponse:
    """Export filtered vehicle crossing events as a downloadable CSV file."""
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
        rows = query.order_by(VehicleEvent.crossing_timestamp.desc(), VehicleEvent.id.desc()).all()
        csv_content = export_events_to_csv(rows)
        return StreamingResponse(
            iter([csv_content]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=lanepulse_events.csv"},
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error exporting CSV: {exc}",
        )
