"""End-to-end tests for database, worker, duplicate prevention, analytics, and CSV export."""

from datetime import datetime, timedelta, timezone
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import database  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.event_worker import event_worker  # noqa: E402


@pytest.fixture()
def client(tmp_path):
    """Create an isolated database and TestClient per test function."""
    db_file = tmp_path / "test_lanepulse.db"
    test_db_url = f"sqlite:///{db_file.as_posix()}"
    os.environ["DATABASE_URL"] = test_db_url
    os.environ["PROCESSING_MODE"] = "DEMO"

    database.configure_database(test_db_url)
    event_worker.reset_state()

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    event_worker.reset_state()


def _post_event(client: TestClient, **overrides):
    payload = {
        "vehicle_id": "101",
        "session_id": "sess-01",
        "camera_id": "CAM-01",
        "lane_id": "LANE-01",
        "vehicle_class": "car",
        "vehicle_color": "white",
        "direction": "IN",
        "confidence": 0.92,
        "crossing_timestamp": datetime.now(timezone.utc).isoformat(),
        "processing_mode": "DEMO",
    }
    payload.update(overrides)
    return client.post("/api/events", json=payload)


def test_health_and_database_connection(client: TestClient):
    ok, dialect = database.check_db_connection()
    assert ok is True
    assert dialect == "sqlite"

    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["database_connected"] is True
    assert body["worker_running"] is True
    assert body["processing_mode"] == "DEMO"


def test_event_insertion_retrieval_and_duplicate_prevention(client: TestClient):
    r1 = _post_event(client, vehicle_id="201", session_id="s-alpha", direction="IN")
    assert r1.status_code == 202
    assert r1.json()["queued"] is True

    # Same session + camera + lane + tracker ID + direction => duplicate blocked
    r2 = _post_event(client, vehicle_id="201", session_id="s-alpha", direction="IN")
    assert r2.status_code == 202
    assert r2.json()["duplicate_skipped"] is True

    # Different session reusing tracker ID 201 => allowed!
    r3 = _post_event(client, vehicle_id="201", session_id="s-beta", direction="OUT")
    assert r3.status_code == 202
    assert r3.json()["queued"] is True

    event_worker.flush()

    events_resp = client.get("/api/events")
    assert events_resp.status_code == 200
    data = events_resp.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2

    recent_resp = client.get("/api/events/recent?limit=5")
    assert recent_resp.status_code == 200
    assert len(recent_resp.json()) == 2


def test_directions_colors_classes_hourly_density_and_csv(client: TestClient):
    base_time = datetime.now(timezone.utc).replace(minute=15, second=0, microsecond=0)
    samples = [
        ("1", "s1", "CAM-01", "LANE-01", "car", "white", "IN", base_time),
        ("2", "s1", "CAM-01", "LANE-01", "car", "black", "IN", base_time),
        ("3", "s1", "CAM-01", "LANE-02", "truck", "red", "OUT", base_time - timedelta(hours=1)),
        ("4", "s1", "CAM-02", "LANE-01", "bus", "blue", "OUT", base_time - timedelta(hours=1)),
        ("5", "s1", "CAM-02", "LANE-02", "motorcycle", "white", "IN", datetime.now(timezone.utc) - timedelta(seconds=30)),
    ]

    for vid, sess, cam, lane, vcls, vcol, dirc, ts in samples:
        resp = _post_event(
            client,
            vehicle_id=vid,
            session_id=sess,
            camera_id=cam,
            lane_id=lane,
            vehicle_class=vcls,
            vehicle_color=vcol,
            direction=dirc,
            crossing_timestamp=ts.isoformat(),
        )
        assert resp.status_code == 202

    event_worker.flush()

    summary = client.get("/api/analytics/summary").json()
    assert summary["total_vehicles"] == 5
    assert summary["in_count"] == 3
    assert summary["out_count"] == 2
    assert summary["net_flow"] == 1
    assert summary["demo_events_count"] == 5

    directions = {item["label"]: item["count"] for item in client.get("/api/analytics/directions").json()}
    assert directions == {"IN": 3, "OUT": 2}

    colors = {item["label"]: item["count"] for item in client.get("/api/analytics/colors").json()}
    assert colors["white"] == 2
    assert colors["black"] == 1
    assert colors["red"] == 1
    assert colors["blue"] == 1

    classes = {item["label"]: item["count"] for item in client.get("/api/analytics/classes").json()}
    assert classes["car"] == 2
    assert classes["truck"] == 1
    assert classes["bus"] == 1
    assert classes["motorcycle"] == 1

    hourly = client.get("/api/analytics/hourly").json()
    assert len(hourly) == 2
    assert sum(point["total"] for point in hourly) == 5

    density = client.get("/api/analytics/density").json()
    assert density["density_level"] in ("LOW", "MODERATE", "HIGH")
    assert density["recent_event_count"] >= 1
    assert "window_minutes" in density

    # Filter & CSV export
    csv_resp = client.get("/api/export/csv?direction=IN&vehicle_color=white")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    lines = [line for line in csv_resp.text.strip().splitlines() if line]
    assert len(lines) == 3  # header + 2 white IN vehicles
    assert "vehicle_id" in lines[0]
