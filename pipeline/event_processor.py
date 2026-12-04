"""Non-blocking asynchronous event dispatcher from CV pipeline to FastAPI backend."""

from datetime import datetime, timezone
import logging
import queue
import threading
from typing import Optional

import httpx

logger = logging.getLogger("lanepulse.pipeline.dispatcher")


class AsyncEventDispatcher:
    """Decouples GStreamer/DeepStream inference frames from HTTP API latency."""

    def __init__(
        self,
        events_url: str = "http://localhost:8000/api/events",
        telemetry_url: str = "http://localhost:8000/api/pipeline/telemetry",
        timeout_sec: float = 3.0,
        maxsize: int = 2000,
    ) -> None:
        self.events_url = events_url
        self.telemetry_url = telemetry_url
        self.timeout_sec = timeout_sec
        self._queue: queue.Queue[dict] = queue.Queue(maxsize=maxsize)
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.sent_count = 0
        self.failed_count = 0

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._worker_loop,
            name="pipeline-event-dispatcher",
            daemon=True,
        )
        self._thread.start()

    def stop(self, timeout: float = 3.0) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout)

    def publish_crossing(
        self,
        vehicle_id: str,
        camera_id: str,
        lane_id: str,
        session_id: str,
        vehicle_class: str,
        vehicle_color: str,
        direction: str,
        confidence: float,
        processing_mode: str = "DEEPSTREAM",
        crossing_timestamp: Optional[datetime] = None,
    ) -> bool:
        """Enqueue a vehicle crossing event without blocking the video probe."""
        ts = crossing_timestamp or datetime.now(timezone.utc)
        payload = {
            "vehicle_id": str(vehicle_id),
            "session_id": session_id,
            "camera_id": camera_id,
            "lane_id": lane_id,
            "vehicle_class": vehicle_class,
            "vehicle_color": vehicle_color,
            "direction": direction,
            "confidence": round(float(confidence), 4),
            "crossing_timestamp": ts.isoformat(),
            "processing_mode": processing_mode,
        }
        try:
            self._queue.put_nowait(payload)
            return True
        except queue.Full:
            logger.warning("Pipeline event queue full; dropping event %s", payload["vehicle_id"])
            return False

    def send_fps_telemetry(self, fps: float) -> None:
        """Best-effort non-critical FPS update to backend."""
        try:
            httpx.post(
                self.telemetry_url,
                json={"fps": round(float(fps), 2)},
                timeout=1.5,
            )
        except Exception:
            pass

    def _worker_loop(self) -> None:
        with httpx.Client(timeout=self.timeout_sec) as client:
            while not self._stop_event.is_set() or not self._queue.empty():
                try:
                    payload = self._queue.get(timeout=0.25)
                except queue.Empty:
                    continue

                try:
                    response = client.post(self.events_url, json=payload)
                    response.raise_for_status()
                    self.sent_count += 1
                except Exception as exc:
                    self.failed_count += 1
                    logger.warning("Failed to dispatch event to backend: %s", exc)
                finally:
                    self._queue.task_done()
