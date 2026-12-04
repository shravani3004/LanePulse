# LanePulse REST API Documentation

Base URL: `http://localhost:8000` (Interactive OpenAPI docs available at `/docs`).

## 1. Health & Telemetry

### `GET /api/health`
Returns backend health, database connection & dialect, worker queue size, last event timestamp, FPS (when reported), and MediaMTX stream URLs.

### `POST /api/pipeline/telemetry`
Accepts `{ "fps": 29.4 }` from the vision pipeline to expose live inference FPS on the dashboard.

---

## 2. Event Ingestion & Retrieval

### `POST /api/events`
Queues a vehicle crossing event asynchronously (`202 Accepted`).
```json
{
  "vehicle_id": "1042",
  "session_id": "live-session-01",
  "camera_id": "CAM-01",
  "lane_id": "LANE-01",
  "vehicle_class": "car",
  "vehicle_color": "white",
  "direction": "IN",
  "confidence": 0.93,
  "crossing_timestamp": "2026-12-03T14:30:00Z",
  "processing_mode": "DEEPSTREAM"
}
```

### `GET /api/events`
Paginated vehicle events.
- **Query Params:** `page`, `page_size`, `camera_id`, `lane_id`, `direction`, `vehicle_class`, `vehicle_color`, `processing_mode`, `date` (`YYYY-MM-DD`), `date_from`, `date_to`.

### `GET /api/events/recent`
Returns the latest `limit` events (default `15`, max `100`) with the same filter parameters.

### `POST /api/demo/simulate`
Generates `count` (1–100) explicitly labelled `DEMO` events. Returns `403 Forbidden` if `PROCESSING_MODE` is `DEEPSTREAM`.

---

## 3. Analytics & Export

| Endpoint | Description |
| :--- | :--- |
| `GET /api/analytics/summary` | Total vehicles, IN count, OUT count, net flow, peak hour, busiest lane |
| `GET /api/analytics/directions` | IN vs OUT counts and percentage shares |
| `GET /api/analytics/colors` | Vehicle colour distribution (`white`, `black`, `silver`, `grey`, `red`, `blue`, `other`) |
| `GET /api/analytics/classes` | Vehicle class distribution (`car`, `bus`, `truck`, `motorcycle`) |
| `GET /api/analytics/lanes` | Lane-wise event breakdown |
| `GET /api/analytics/hourly` | Hourly IN, OUT, and total traffic counts |
| `GET /api/analytics/density` | Rolling-window traffic density (`LOW`, `MODERATE`, `HIGH`) with explanation |
| `GET /api/analytics/cameras` | Distinct camera IDs and lane IDs |
| `GET /api/export/csv` | Downloads filtered vehicle events as `lanepulse_events.csv` |
