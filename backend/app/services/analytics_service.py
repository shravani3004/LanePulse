"""Analytics queries, filtering, density computation, and CSV export helpers."""

from collections import Counter, defaultdict
import csv
from datetime import date, datetime, time as dt_time, timedelta, timezone
import io
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Query, Session

from app.config import get_settings
from app.models import VehicleEvent
from app.schemas import (
    AnalyticsSummaryResponse,
    CategoryCount,
    HourlyTrafficPoint,
    TrafficDensityResponse,
)


def apply_event_filters(
    query: Query,
    camera_id: Optional[str] = None,
    lane_id: Optional[str] = None,
    direction: Optional[str] = None,
    vehicle_class: Optional[str] = None,
    vehicle_color: Optional[str] = None,
    processing_mode: Optional[str] = None,
    target_date: Optional[date] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> Query:
    """Apply shared filter predicates to a VehicleEvent SQLAlchemy query."""
    if camera_id and camera_id.upper() != "ALL":
        query = query.filter(VehicleEvent.camera_id == camera_id)
    if lane_id and lane_id.upper() != "ALL":
        query = query.filter(VehicleEvent.lane_id == lane_id)
    if direction and direction.upper() != "ALL":
        query = query.filter(VehicleEvent.direction == direction.upper())
    if vehicle_class and vehicle_class.lower() != "all":
        query = query.filter(VehicleEvent.vehicle_class == vehicle_class.lower())
    if vehicle_color and vehicle_color.lower() != "all":
        normalized_color = "grey" if vehicle_color.lower() == "gray" else vehicle_color.lower()
        query = query.filter(VehicleEvent.vehicle_color == normalized_color)
    if processing_mode and processing_mode.upper() != "ALL":
        query = query.filter(VehicleEvent.processing_mode == processing_mode.upper())

    if target_date is not None:
        date_from = target_date
        date_to = target_date

    if date_from is not None:
        start_dt = datetime.combine(date_from, dt_time.min, tzinfo=timezone.utc)
        query = query.filter(VehicleEvent.crossing_timestamp >= start_dt)
    if date_to is not None:
        end_dt = datetime.combine(date_to, dt_time.max, tzinfo=timezone.utc)
        query = query.filter(VehicleEvent.crossing_timestamp <= end_dt)

    return query


def _to_category_counts(counter: Counter[str], total: int) -> list[CategoryCount]:
    if total == 0:
        return []
    return [
        CategoryCount(
            label=label,
            count=count,
            percentage=round((count / total) * 100, 1),
        )
        for label, count in counter.most_common()
    ]


def get_summary_metrics(
    db: Session,
    camera_id: Optional[str] = None,
    lane_id: Optional[str] = None,
    target_date: Optional[date] = None,
) -> AnalyticsSummaryResponse:
    """Compute overall IN/OUT counts, busiest lane, and peak hour."""
    settings = get_settings()
    base_query = apply_event_filters(
        db.query(VehicleEvent),
        camera_id=camera_id,
        lane_id=lane_id,
        target_date=target_date,
    )
    rows = base_query.all()

    total = len(rows)
    in_count = sum(1 for r in rows if r.direction == "IN")
    out_count = sum(1 for r in rows if r.direction == "OUT")
    demo_count = sum(1 for r in rows if r.processing_mode == "DEMO")
    ds_count = sum(1 for r in rows if r.processing_mode == "DEEPSTREAM")

    hour_counts: Counter[str] = Counter()
    lane_counts: Counter[str] = Counter()
    for row in rows:
        ts = row.crossing_timestamp
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        hour_label = ts.astimezone(timezone.utc).strftime("%H:00")
        hour_counts[hour_label] += 1
        lane_counts[row.lane_id] += 1

    peak_hour, peak_hour_count = (
        hour_counts.most_common(1)[0] if hour_counts else (None, 0)
    )
    busiest_lane = lane_counts.most_common(1)[0][0] if lane_counts else None

    return AnalyticsSummaryResponse(
        total_vehicles=total,
        in_count=in_count,
        out_count=out_count,
        net_flow=in_count - out_count,
        peak_hour=peak_hour,
        peak_hour_count=peak_hour_count,
        busiest_lane=busiest_lane,
        processing_mode=settings.PROCESSING_MODE.upper(),
        demo_events_count=demo_count,
        deepstream_events_count=ds_count,
    )


def get_distribution(
    db: Session,
    field_name: str,
    camera_id: Optional[str] = None,
    lane_id: Optional[str] = None,
    target_date: Optional[date] = None,
) -> list[CategoryCount]:
    """Return count and percentage distribution for direction, vehicle_color, or vehicle_class."""
    column = getattr(VehicleEvent, field_name)
    query = apply_event_filters(
        db.query(column, func.count(VehicleEvent.id)),
        camera_id=camera_id,
        lane_id=lane_id,
        target_date=target_date,
    ).group_by(column)

    results = query.all()
    counter: Counter[str] = Counter({str(label): int(cnt) for label, cnt in results})
    total = sum(counter.values())
    return _to_category_counts(counter, total)


def get_hourly_traffic(
    db: Session,
    camera_id: Optional[str] = None,
    lane_id: Optional[str] = None,
    target_date: Optional[date] = None,
) -> list[HourlyTrafficPoint]:
    """Aggregate IN, OUT, and total traffic grouped by UTC hour."""
    rows = apply_event_filters(
        db.query(VehicleEvent.crossing_timestamp, VehicleEvent.direction),
        camera_id=camera_id,
        lane_id=lane_id,
        target_date=target_date,
    ).all()

    buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"IN": 0, "OUT": 0})
    for ts, direction in rows:
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        hour_key = ts.astimezone(timezone.utc).strftime("%H:00")
        if direction in ("IN", "OUT"):
            buckets[hour_key][direction] += 1

    points: list[HourlyTrafficPoint] = []
    for hour in sorted(buckets.keys()):
        in_cnt = buckets[hour]["IN"]
        out_cnt = buckets[hour]["OUT"]
        points.append(
            HourlyTrafficPoint(
                hour=hour,
                in_count=in_cnt,
                out_count=out_cnt,
                total=in_cnt + out_cnt,
            )
        )
    return points


def get_traffic_density(
    db: Session,
    camera_id: Optional[str] = None,
    lane_id: Optional[str] = None,
) -> TrafficDensityResponse:
    """Compute a transparent traffic density indicator over a recent rolling window."""
    settings = get_settings()
    window_minutes = max(1, settings.DENSITY_WINDOW_MINUTES)
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)

    query = apply_event_filters(
        db.query(func.count(VehicleEvent.id)),
        camera_id=camera_id,
        lane_id=lane_id,
    ).filter(VehicleEvent.crossing_timestamp >= cutoff)

    recent_count = int(query.scalar() or 0)
    events_per_min = round(recent_count / window_minutes, 2)

    if recent_count <= settings.DENSITY_LOW_MAX:
        level = "LOW"
    elif recent_count <= settings.DENSITY_MODERATE_MAX:
        level = "MODERATE"
    else:
        level = "HIGH"

    explanation = (
        f"Density is classified using vehicle crossings in the last {window_minutes} minutes: "
        f"LOW (0-{settings.DENSITY_LOW_MAX}), "
        f"MODERATE ({settings.DENSITY_LOW_MAX + 1}-{settings.DENSITY_MODERATE_MAX}), "
        f"HIGH (>{settings.DENSITY_MODERATE_MAX}). "
        f"Observed {recent_count} events ({events_per_min} vehicles/min)."
    )

    return TrafficDensityResponse(
        density_level=level,
        recent_event_count=recent_count,
        window_minutes=window_minutes,
        events_per_minute=events_per_min,
        formula_explanation=explanation,
        thresholds={
            "low_max": settings.DENSITY_LOW_MAX,
            "moderate_max": settings.DENSITY_MODERATE_MAX,
        },
    )


def export_events_to_csv(events: list[VehicleEvent]) -> str:
    """Serialize filtered VehicleEvent ORM objects into CSV text."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "event_key",
            "session_id",
            "vehicle_id",
            "camera_id",
            "lane_id",
            "vehicle_class",
            "vehicle_color",
            "direction",
            "confidence",
            "crossing_timestamp",
            "processing_mode",
            "created_at",
        ]
    )
    for event in events:
        writer.writerow(
            [
                event.id,
                event.event_key,
                event.session_id,
                event.vehicle_id,
                event.camera_id,
                event.lane_id,
                event.vehicle_class,
                event.vehicle_color,
                event.direction,
                f"{event.confidence:.4f}",
                event.crossing_timestamp.isoformat() if event.crossing_timestamp else "",
                event.processing_mode,
                event.created_at.isoformat() if event.created_at else "",
            ]
        )
    return buffer.getvalue()
