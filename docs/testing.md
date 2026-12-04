# LanePulse Testing Guide

## Automated Test Suites

### 1. Backend API, Database & Worker Tests
Located in `backend/tests/test_api.py`. Covers:
1. Database connectivity check (`check_db_connection`)
2. ORM table creation (`vehicle_events` schema & indexes)
3. `GET /api/health` telemetry response
4. Asynchronous event ingestion (`POST /api/events`) and worker persistence
5. Event retrieval and pagination (`GET /api/events`, `GET /api/events/recent`)
6. Direction-aware `IN` and `OUT` counting
7. Duplicate prevention within the same session AND tracker ID reuse across different sessions
8. Vehicle colour analytics (`GET /api/analytics/colors`)
9. Vehicle class analytics (`GET /api/analytics/classes`)
10. Hourly traffic aggregation (`GET /api/analytics/hourly`) and traffic density (`GET /api/analytics/density`)
11. Filtered CSV export (`GET /api/export/csv`)

Run from `LanePulse/backend`:
```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

### 2. Computer Vision Geometry & Tracker Tests
Located in `pipeline/tests/test_pipeline_modules.py`. Covers:
- `LineCounter` IN/OUT direction detection and deadband jitter suppression
- `classify_vehicle_color` center-cropped HSV classification
- `SimpleIoUTracker` persistent ID assignment

Run from `LanePulse`:
```powershell
.\backend\.venv\Scripts\python.exe -m pytest pipeline/tests -v
```

### 3. Frontend Build & End-to-End Verification
Build production bundle from `LanePulse/frontend`:
```powershell
npm run build
```

End-to-end live check:
1. Start FastAPI (`uvicorn app.main:app --port 8000`)
2. Start Vite (`npm run dev`)
3. Open `http://localhost:5173`, trigger `Generate 12 DEMO Events` (or run `pipeline/scripts/demo_generator.py`), verify charts, table, filters, and CSV download update cleanly.
