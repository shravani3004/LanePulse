"""Pydantic schemas for request validation and consistent API responses."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_CLASSES = ("car", "bus", "truck", "motorcycle")
ALLOWED_COLORS = ("white", "black", "silver", "grey", "red", "blue", "other")
ALLOWED_DIRECTIONS = ("IN", "OUT")
ALLOWED_MODES = ("DEEPSTREAM", "DEMO")


class VehicleEventCreate(BaseModel):
    """Payload accepted from DeepStream pipeline or DEMO generator."""

    vehicle_id: str = Field(..., min_length=1, max_length=64, examples=["1042"])
    session_id: str = Field(default="default-session", min_length=1, max_length=64)
    camera_id: str = Field(..., min_length=1, max_length=64, examples=["CAM-01"])
    lane_id: str = Field(default="LANE-01", min_length=1, max_length=64, examples=["LANE-01"])
    vehicle_class: str = Field(..., examples=["car"])
    vehicle_color: str = Field(default="other", examples=["white"])
    direction: Literal["IN", "OUT"]
    confidence: float = Field(..., ge=0.0, le=1.0, examples=[0.91])
    crossing_timestamp: Optional[datetime] = None
    processing_mode: Literal["DEEPSTREAM", "DEMO"] = "DEMO"
    event_key: Optional[str] = Field(default=None, max_length=160)

    @field_validator("vehicle_id", "session_id", "camera_id", "lane_id", mode="before")
    @classmethod
    def coerce_non_empty_str(cls, value: object) -> str:
        text = str(value).strip()
        if not text:
            raise ValueError("Identifier cannot be empty")
        return text

    @field_validator("vehicle_class", mode="before")
    @classmethod
    def normalize_vehicle_class(cls, value: object) -> str:
        normalized = str(value).strip().lower()
        aliases = {"motorbike": "motorcycle", "bike": "motorcycle", "suv": "car", "sedan": "car"}
        normalized = aliases.get(normalized, normalized)
        if normalized not in ALLOWED_CLASSES:
            raise ValueError(f"vehicle_class must be one of {ALLOWED_CLASSES}")
        return normalized

    @field_validator("vehicle_color", mode="before")
    @classmethod
    def normalize_vehicle_color(cls, value: object) -> str:
        normalized = str(value).strip().lower()
        if normalized == "gray":
            normalized = "grey"
        if normalized not in ALLOWED_COLORS:
            return "other"
        return normalized

    @field_validator("direction", mode="before")
    @classmethod
    def normalize_direction(cls, value: object) -> str:
        normalized = str(value).strip().upper()
        if normalized not in ALLOWED_DIRECTIONS:
            raise ValueError(f"direction must be one of {ALLOWED_DIRECTIONS}")
        return normalized


class VehicleEventOut(BaseModel):
    """Serialized vehicle crossing event returned by the API."""

    id: int
    event_key: str
    session_id: str
    vehicle_id: str
    camera_id: str
    lane_id: str
    vehicle_class: str
    vehicle_color: str
    direction: str
    confidence: float
    crossing_timestamp: datetime
    processing_mode: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventIngestResponse(BaseModel):
    """Response returned when an event is accepted into the async queue."""

    status: str
    queued: bool
    duplicate_skipped: bool = False
    event_key: str
    queue_size: int
    message: str


class PaginatedEventsResponse(BaseModel):
    """Paginated event list response."""

    items: list[VehicleEventOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class AnalyticsSummaryResponse(BaseModel):
    """High-level traffic summary metrics."""

    total_vehicles: int
    in_count: int
    out_count: int
    net_flow: int
    peak_hour: Optional[str]
    peak_hour_count: int
    busiest_lane: Optional[str]
    processing_mode: str
    demo_events_count: int
    deepstream_events_count: int


class CategoryCount(BaseModel):
    """Count and percentage share for a single category (class, color, direction, lane)."""

    label: str
    count: int
    percentage: float


class HourlyTrafficPoint(BaseModel):
    """Hourly IN/OUT/Total breakdown."""

    hour: str
    in_count: int
    out_count: int
    total: int


class TrafficDensityResponse(BaseModel):
    """Current traffic density indicator derived from recent events."""

    density_level: Literal["LOW", "MODERATE", "HIGH"]
    recent_event_count: int
    window_minutes: int
    events_per_minute: float
    formula_explanation: str
    thresholds: dict[str, int]


class HealthResponse(BaseModel):
    """System and pipeline health telemetry."""

    status: str
    app_name: str
    version: str
    processing_mode: str
    database_connected: bool
    database_dialect: str
    queue_size: int
    queue_capacity: int
    worker_running: bool
    total_processed_by_worker: int
    total_duplicates_skipped: int
    total_errors: int
    last_event_time: Optional[datetime]
    pipeline_fps: Optional[float] = None
    stream_urls: dict[str, str]
