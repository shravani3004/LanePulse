# LanePulse System Architecture

## 1. High-Level Data Flow

```text
+-------------------+       RTSP       +------------------+       RTSP        +-----------------------------+
|  FFmpeg Publisher | ---------------> |     MediaMTX     | ----------------> |  NVIDIA DeepStream 8.0      |
|  (MP4 / Live Cam) |                  |  (RTSP + HLS)    |                   |  nvstreammux -> PGIE ->     |
+-------------------+                  +------------------+                   |  NvDCF -> SGIE ->           |
                                                ^                             |  nvdsanalytics -> nvdsosd   |
                                                | Annotated RTSP              +-----------------------------+
                                                +-----------------------------------+       |
                                                                                    | Async HTTP POST
+-------------------+      HLS (.m3u8)                                              v       v
|  React Dashboard  | <----------------------- MediaMTX                    +-----------------------------+
|  (Vite + hls.js)  |                                                      |  FastAPI Backend            |
|                   | <=================== REST JSON API ================= |  Queue + EventWorker Thread |
+-------------------+                                                      +-----------------------------+
                                                                                            |
                                                                                            v
                                                                           +-----------------------------+
                                                                           |  PostgreSQL (`lanepulse`)   |
                                                                           |  `vehicle_events` table     |
                                                                           +-----------------------------+
```

## 2. Decoupled Processing Design

1. **Non-blocking Inference Loop:**
   - Inside `pipeline/deepstream_pipeline.py`, the GStreamer pad probe extracts `NvDsObjectMeta`, computes line crossings via `LineCounter` (or `nvdsanalytics`), and pushes events into `AsyncEventDispatcher`'s in-memory `queue.Queue`.
   - A separate background thread posts JSON payloads to `POST /api/events` so network or DB latency never stalls video frame processing.

2. **Non-blocking Backend Ingestion:**
   - `POST /api/events` validates payloads via Pydantic (`VehicleEventCreate`), performs an in-memory duplicate check (`RecentEventDeduplicator`), enqueues the event, and immediately returns `202 Accepted`.
   - `EventWorker` drains batches from the queue on a daemon thread and inserts rows into PostgreSQL (`vehicle_events`) with database-level unique constraint protection (`uq_vehicle_crossing_identity`).

3. **Duplicate Crossing Prevention:**
   - Every crossing generates a deterministic `event_key`: `{session_id}:{camera_id}:{lane_id}:{vehicle_id}:{direction}`.
   - Because tracker IDs (`vehicle_id`) can reset across restarts or cameras, `session_id`, `camera_id`, and `lane_id` are part of the uniqueness boundary.
   - Inside `LineCounter`, a configurable pixel `deadband_px` (hysteresis zone) ensures bounding-box jitter around the virtual line does not emit repeated crossings.

4. **DEMO vs DEEPSTREAM Separation:**
   - `PROCESSING_MODE=DEMO` enables `/api/demo/simulate` and `pipeline/scripts/demo_generator.py`, tagging every event `processing_mode="DEMO"`.
   - `PROCESSING_MODE=DEEPSTREAM` disables demo simulation and expects real events from `pipeline/deepstream_pipeline.py` tagged `processing_mode="DEEPSTREAM"`.
