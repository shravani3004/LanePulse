# LanePulse – Real-Time Vehicle Analytics Pipeline

**LanePulse** is a modular, real-time traffic video analytics system built with **NVIDIA DeepStream 8.0**, **MediaMTX**, **FastAPI**, **PostgreSQL**, and **React (Vite + Recharts + hls.js)**. It detects and tracks vehicles across virtual lane lines, estimates approximate vehicle paint colour, determines `IN` vs `OUT` crossing direction, and streams live analytics to a dark-themed operations dashboard.

---

## Problem Statement

Manual traffic monitoring and basic total-vehicle counters fail to provide actionable directional flow (`IN` vs `OUT`), vehicle composition (`car`, `bus`, `truck`, `motorcycle`), approximate colour metadata, or peak-hour congestion insights. Additionally, naive line-crossing scripts frequently double-count vehicles due to bounding-box jitter and block inference loops with synchronous database writes.

## Objectives

1. Ingest RTSP / MP4 traffic streams via **MediaMTX** and **FFmpeg**.
2. Run hardware-accelerated detection, tracking (`NvDCF`), colour classification, and line-crossing analytics in **NVIDIA DeepStream 8.0**.
3. Prevent duplicate crossings using hysteresis deadbands and session-scoped unique event identities.
4. Persist crossing events asynchronously via a thread-safe queue and background worker into **PostgreSQL** (`lanepulse`).
5. Expose filtered analytics, traffic density indicators, and CSV exports over a **FastAPI** REST API to a **React** dashboard.
6. Support an explicit **DEMO** mode so the full backend, database, and dashboard can be demonstrated and tested independently of NVIDIA GPU hardware.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Video Ingestion & Streaming** | MediaMTX (RTSP / HLS), FFmpeg |
| **Computer Vision** | NVIDIA DeepStream SDK 8.0, GStreamer, PGIE (`nvinfer`), NvDCF (`nvtracker`), SGIE / HSV Colour Classifier, `nvdsanalytics`, `nvdsosd`, TensorRT / ONNX |
| **Backend API** | Python 3, FastAPI, Uvicorn, SQLAlchemy, Pydantic, `psycopg`, Thread-safe Queue Worker |
| **Database** | PostgreSQL (`lanepulse`) with SQLite local development fallback |
| **Frontend Dashboard** | React 18, Vite, JavaScript, Plain CSS, Recharts, Axios, `hls.js` |
| **Deployment** | Docker Compose, `.env` configuration |

---

## System Architecture

```text
MP4 / Camera ──(FFmpeg)──> MediaMTX (RTSP :8554 / HLS :8888)
                                 │
                                 ▼
                    NVIDIA DeepStream 8.0 Pipeline
        (nvstreammux → PGIE → NvDCF → SGIE → nvdsanalytics → nvdsosd)
                                 │
          ┌──────────────────────┴──────────────────────┐
          ▼ Annotated RTSP                              ▼ Async HTTP Queue
      MediaMTX ──(HLS)──> React Dashboard       FastAPI + EventWorker ──> PostgreSQL
```

---

## Project Directory Structure

```text
LanePulse/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── config.py
│   │   ├── routes/
│   │   │   ├── events.py
│   │   │   ├── analytics.py
│   │   │   └── health.py
│   │   └── services/
│   │       ├── event_worker.py
│   │       ├── analytics_service.py
│   │       └── event_validation.py
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── package.json
│   └── index.html
├── pipeline/
│   ├── config/
│   │   ├── config.yaml
│   │   ├── pgie_vehicle_config.txt
│   │   ├── sgie_color_config.txt
│   │   ├── tracker_nvdcf.yml
│   │   └── nvdsanalytics_config.txt
│   ├── models/
│   ├── scripts/
│   │   ├── demo_generator.py
│   │   ├── publish_rtsp.ps1
│   │   └── publish_rtsp.sh
│   ├── tests/
│   ├── deepstream_pipeline.py
│   ├── event_processor.py
│   ├── line_counter.py
│   ├── color_classifier.py
│   └── tracker.py
├── mediamtx/
│   └── mediamtx.yml
├── data/videos/
├── docs/
│   ├── architecture.md
│   ├── api_documentation.md
│   └── testing.md
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## Database Schema (`lanepulse`)

Table: `vehicle_events`

| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | `INTEGER` (PK) | Auto-increment primary key |
| `event_key` | `VARCHAR(160)` (Unique) | `{session_id}:{camera_id}:{lane_id}:{vehicle_id}:{direction}` |
| `session_id` | `VARCHAR(64)` | Separates tracker IDs reused across restarts |
| `vehicle_id` | `VARCHAR(64)` | Tracker ID assigned by NvDCF / tracker |
| `camera_id` | `VARCHAR(64)` | Camera identifier (e.g., `CAM-01`) |
| `lane_id` | `VARCHAR(64)` | Lane identifier (e.g., `LANE-01`) |
| `vehicle_class` | `VARCHAR(32)` | `car`, `bus`, `truck`, `motorcycle` |
| `vehicle_color` | `VARCHAR(32)` | `white`, `black`, `silver`, `grey`, `red`, `blue`, `other` |
| `direction` | `VARCHAR(8)` | `IN` or `OUT` |
| `confidence` | `FLOAT` | Detection confidence (`0.0` – `1.0`) |
| `crossing_timestamp` | `TIMESTAMPTZ` | UTC timestamp of line crossing |
| `processing_mode` | `VARCHAR(16)` | `DEEPSTREAM` or `DEMO` |
| `created_at` | `TIMESTAMPTZ` | Database insertion timestamp |

---

## Unique Features

1. **Direction-Aware Counting:** Tracks `IN`, `OUT`, and `net_flow` separately.
2. **Colour & Class Analytics:** Approximates paint colour using SGIE or center-cropped HSV analysis to ignore background road pixels.
3. **Smart Duplicate Prevention:** Combines a pixel hysteresis deadband in `LineCounter` with a session-scoped unique constraint (`uq_vehicle_crossing_identity`).
4. **Lane & Multi-Camera Support:** Filters and aggregates by `camera_id` and `lane_id`.
5. **Peak Traffic & Density Indicator:** Computes busiest hour and classifies current traffic density (`LOW`, `MODERATE`, `HIGH`) with a transparent rolling-window formula.
6. **Non-Blocking Event Pipeline:** Both the CV pipeline and FastAPI backend use thread-safe queues and background workers.
7. **Filtered CSV Export & Health Monitoring:** Exports filtered datasets and monitors DB dialect, worker queue depth, and pipeline FPS.

---

## Installation & Running Instructions

### Option A: Docker Compose (PostgreSQL + MediaMTX + Backend)
```bash
docker compose up --build -d
```

### Option B: Local Development (Windows / Linux)

1. **Backend (FastAPI)**
```powershell
cd LanePulse\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
*(In `backend/.env`, set `DATABASE_URL=postgresql+psycopg://lanepulse:lanepulse@localhost:5432/lanepulse` when PostgreSQL is running, or `sqlite:///./lanepulse_dev.db` for local testing without PostgreSQL.)*

2. **Frontend (React + Vite)**
```powershell
cd LanePulse\frontend
npm run dev
```
Open `http://localhost:5173`.

3. **DEMO Mode Event Generation**
- Click **Generate 12 DEMO Events** in the dashboard, or run:
```powershell
cd LanePulse
.\backend\.venv\Scripts\python.exe pipeline\scripts\demo_generator.py --count 25
```

4. **DeepStream 8.0 Pipeline (NVIDIA GPU Linux Host)**
- Place TensorRT/ONNX models in `pipeline/models/` (see `pipeline/models/README.md`).
- Start MediaMTX and publish an RTSP feed with `pipeline/scripts/publish_rtsp.sh`.
- Set `PROCESSING_MODE=DEEPSTREAM` in `backend/.env` and run:
```bash
python3 -m pipeline.deepstream_pipeline --config pipeline/config/config.yaml
```

---

## Screenshots

- `[Placeholder: Dashboard Overview in DEMO Mode]`
- `[Placeholder: Hourly Traffic & Vehicle Colour Charts]`
- `[Placeholder: Annotated DeepStream HLS Stream View]`

---

## Viva Explanation Guide (For MCA Presentation)

- **Why use a Queue + Background Worker?** Database writes take milliseconds and can spike under load; putting them on a separate thread ensures the video inference loop stays at real-time FPS.
- **How do you avoid double-counting a vehicle?** First, `LineCounter` uses a deadband around the virtual line so small bounding-box jitters don't trigger crossings. Second, the database enforces a unique key combining `session_id`, `camera_id`, `lane_id`, `vehicle_id`, and `direction`.
- **Why include `session_id` in the unique key?** When a camera or DeepStream pipeline restarts, the tracker resets IDs starting from `1` again. Including `session_id` prevents new vehicles from colliding with yesterday's vehicle `#1`.
- **How does colour detection avoid road tarmac bias?** `color_classifier.py` crops only the central 60% of the detected vehicle bounding box and filters out extreme shadow/glare pixels before evaluating HSV thresholds.

---

## Limitations & Future Scope

- **Current Environment Limitation:** NVIDIA DeepStream SDK 8.0 requires an NVIDIA GPU on Linux and is not executable on a standard Windows laptop without DeepStream; the DeepStream integration is cleanly isolated in `pipeline/deepstream_pipeline.py` and `pipeline/config/`.
- **Future Scope:** Multi-stream DeepStream batching (`nvstreammux` with 4+ RTSP cameras), speed estimation via homography calibration, ANPR (license plate recognition) SGIE integration, and WebSocket push updates.
