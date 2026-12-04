"""Event normalization, identity generation, and duplicate validation."""

from collections import OrderedDict
from datetime import datetime, timezone
import threading

from app.schemas import VehicleEventCreate


def build_event_key(payload: VehicleEventCreate) -> str:
    """Create a deterministic crossing identity key across sessions and cameras."""
    if payload.event_key:
        return payload.event_key.strip()
    return (
        f"{payload.session_id}:{payload.camera_id}:"
        f"{payload.lane_id}:{payload.vehicle_id}:{payload.direction}"
    )


def normalize_timestamp(ts: datetime | None) -> datetime:
    """Ensure crossing_timestamp is always timezone-aware UTC."""
    if ts is None:
        return datetime.now(timezone.utc)
    if ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc)


def prepare_event_record(payload: VehicleEventCreate) -> dict:
    """Convert a validated VehicleEventCreate payload into an ORM-ready dict."""
    return {
        "event_key": build_event_key(payload),
        "session_id": payload.session_id,
        "vehicle_id": payload.vehicle_id,
        "camera_id": payload.camera_id,
        "lane_id": payload.lane_id,
        "vehicle_class": payload.vehicle_class,
        "vehicle_color": payload.vehicle_color,
        "direction": payload.direction,
        "confidence": round(float(payload.confidence), 4),
        "crossing_timestamp": normalize_timestamp(payload.crossing_timestamp),
        "processing_mode": payload.processing_mode,
    }


class RecentEventDeduplicator:
    """Thread-safe bounded cache to reject duplicate crossings before DB hits."""

    def __init__(self, max_entries: int = 10000) -> None:
        self._max_entries = max_entries
        self._seen: OrderedDict[str, None] = OrderedDict()
        self._lock = threading.Lock()

    def is_duplicate_and_remember(self, event_key: str) -> bool:
        """Return True if event_key was already seen recently; otherwise remember it."""
        with self._lock:
            if event_key in self._seen:
                self._seen.move_to_end(event_key)
                return True
            self._seen[event_key] = None
            if len(self._seen) > self._max_entries:
                self._seen.popitem(last=False)
            return False

    def clear(self) -> None:
        """Reset cached keys (useful in test isolation)."""
        with self._lock:
            self._seen.clear()
