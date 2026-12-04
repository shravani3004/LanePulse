"""Thread-safe queue and background worker for asynchronous event persistence."""

from datetime import datetime
import logging
import queue
import threading
import time
from typing import Optional

from sqlalchemy.exc import IntegrityError

from app import database
from app.config import get_settings
from app.models import VehicleEvent
from app.schemas import VehicleEventCreate
from app.services.event_validation import RecentEventDeduplicator, prepare_event_record

logger = logging.getLogger("lanepulse.worker")


class EventWorker:
    """Consumes queued vehicle crossing events and writes them to the database asynchronously."""

    def __init__(self) -> None:
        settings = get_settings()
        self._queue: queue.Queue[dict] = queue.Queue(maxsize=settings.EVENT_QUEUE_MAXSIZE)
        self._batch_size = settings.WORKER_BATCH_SIZE
        self._poll_interval = settings.WORKER_POLL_INTERVAL
        self._dedup = RecentEventDeduplicator(max_entries=15000)
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._metrics_lock = threading.Lock()

        self.total_processed: int = 0
        self.total_duplicates_skipped: int = 0
        self.total_errors: int = 0
        self.last_event_time: Optional[datetime] = None
        self.pipeline_fps: Optional[float] = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def queue_size(self) -> int:
        return self._queue.qsize()

    @property
    def queue_capacity(self) -> int:
        return self._queue.maxsize

    def start(self) -> None:
        """Start the background persistence thread if not already running."""
        if self.is_running:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop,
            name="lanepulse-event-worker",
            daemon=True,
        )
        self._thread.start()
        logger.info("EventWorker background thread started.")

    def stop(self, timeout: float = 5.0) -> None:
        """Signal worker shutdown and flush remaining queued events."""
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout)
        self._drain_remaining()
        logger.info("EventWorker stopped.")

    def reset_state(self) -> None:
        """Clear queued items, deduplicator cache, and counters (for tests)."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                break
        self._dedup.clear()
        with self._metrics_lock:
            self.total_processed = 0
            self.total_duplicates_skipped = 0
            self.total_errors = 0
            self.last_event_time = None
            self.pipeline_fps = None

    def update_pipeline_fps(self, fps: Optional[float]) -> None:
        """Record latest reported FPS from the video pipeline."""
        with self._metrics_lock:
            self.pipeline_fps = fps

    def enqueue(self, payload: VehicleEventCreate) -> tuple[bool, bool, str]:
        """Validate and enqueue a crossing event without blocking the caller.

        Returns:
            (queued, duplicate_skipped, event_key)
        """
        record = prepare_event_record(payload)
        event_key = record["event_key"]

        if self._dedup.is_duplicate_and_remember(event_key):
            with self._metrics_lock:
                self.total_duplicates_skipped += 1
            return False, True, event_key

        self._queue.put_nowait(record)
        return True, False, event_key

    def flush(self, timeout: float = 3.0) -> None:
         """Wait until all queued events have been persisted."""
         deadline = time.monotonic() + timeout

         if not self.is_running:
            self._drain_remaining()

         while self._queue.unfinished_tasks > 0:
            if time.monotonic() >= deadline:
                logger.warning(
                    "Flush timed out with %s unfinished events.",
                    self._queue.unfinished_tasks,
                )
                return
            time.sleep(0.01)

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            batch = self._collect_batch()
            if batch:
                self._persist_batch(batch)
            else:
                time.sleep(self._poll_interval)

    def _drain_remaining(self) -> None:
        while not self._queue.empty():
            batch = self._collect_batch()
            if batch:
                self._persist_batch(batch)

    def _collect_batch(self) -> list[dict]:
        batch: list[dict] = []
        while len(batch) < self._batch_size:
            try:
                item = self._queue.get_nowait()
                batch.append(item)
            except queue.Empty:
                break
        return batch

    def _persist_batch(self, batch: list[dict]) -> None:
        session = database.SessionLocal()
        try:
            for record in batch:
                try:
                    exists = (
                        session.query(VehicleEvent.id)
                        .filter(VehicleEvent.event_key == record["event_key"])
                        .first()
                    )
                    if exists:
                        with self._metrics_lock:
                            self.total_duplicates_skipped += 1
                        continue

                    event = VehicleEvent(**record)
                    session.add(event)
                    session.commit()

                    with self._metrics_lock:
                        self.total_processed += 1
                        self.last_event_time = record["crossing_timestamp"]
                except IntegrityError:
                    session.rollback()
                    with self._metrics_lock:
                        self.total_duplicates_skipped += 1
                except Exception as exc:
                    session.rollback()
                    with self._metrics_lock:
                        self.total_errors += 1
                    logger.exception("Failed to persist vehicle event %s: %s", record.get("event_key"), exc)
                finally:
                    self._queue.task_done()
        finally:
            session.close()


event_worker = EventWorker()
