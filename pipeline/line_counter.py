"""Direction-aware virtual line-crossing detector with anti-jitter hysteresis."""

from dataclasses import dataclass
import math
from typing import Dict, Optional, Tuple


Point = Tuple[float, float]


@dataclass
class CrossingResult:
    """Represents a validated line crossing for a tracked vehicle."""

    vehicle_id: str
    direction: str  # "IN" or "OUT"
    lane_id: str
    camera_id: str
    session_id: str


class LineCounter:
    """Tracks vehicle centroids relative to a virtual line and emits at most one crossing per direction."""

    def __init__(
        self,
        line_start: Point,
        line_end: Point,
        camera_id: str = "CAM-01",
        lane_id: str = "LANE-01",
        session_id: str = "default-session",
        in_direction_sign: int = 1,
        deadband_px: float = 12.0,
        min_track_frames: int = 3,
    ) -> None:
        self.p1 = line_start
        self.p2 = line_end
        self.camera_id = camera_id
        self.lane_id = lane_id
        self.session_id = session_id
        self.in_direction_sign = 1 if in_direction_sign >= 0 else -1
        self.deadband_px = max(0.0, float(deadband_px))
        self.min_track_frames = max(1, int(min_track_frames))

        dx = self.p2[0] - self.p1[0]
        dy = self.p2[1] - self.p1[1]
        self._line_len = math.hypot(dx, dy)
        if self._line_len == 0:
            raise ValueError("line_start and line_end must not be identical.")

        # Store last stable side (-1 or +1) outside the deadband per tracker ID
        self._stable_side: Dict[str, int] = {}
        self._frame_counts: Dict[str, int] = {}
        # Remember counted (vehicle_id, direction) pairs in this session
        self._counted_keys: set[Tuple[str, str]] = set()

    def signed_distance(self, point: Point) -> float:
        """Compute signed perpendicular pixel distance from point to the virtual line."""
        x, y = point
        x1, y1 = self.p1
        x2, y2 = self.p2
        cross = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
        return cross / self._line_len

    def update(self, vehicle_id: str, centroid: Point) -> Optional[CrossingResult]:
        """Update track position and return CrossingResult on a valid non-jitter crossing."""
        vid = str(vehicle_id)
        self._frame_counts[vid] = self._frame_counts.get(vid, 0) + 1

        dist = self.signed_distance(centroid)
        if abs(dist) < self.deadband_px:
            # Inside jitter deadband: wait until vehicle clearly exits the band
            return None

        current_side = 1 if dist > 0 else -1
        previous_side = self._stable_side.get(vid)

        if previous_side is None:
            self._stable_side[vid] = current_side
            return None

        if current_side == previous_side:
            return None

        # Side changed across the deadband! Update stable side.
        self._stable_side[vid] = current_side

        if self._frame_counts[vid] < self.min_track_frames:
            return None

        transition_sign = 1 if (previous_side < 0 and current_side > 0) else -1
        direction = "IN" if transition_sign == self.in_direction_sign else "OUT"

        dedup_key = (vid, direction)
        if dedup_key in self._counted_keys:
            return None

        self._counted_keys.add(dedup_key)
        return CrossingResult(
            vehicle_id=vid,
            direction=direction,
            lane_id=self.lane_id,
            camera_id=self.camera_id,
            session_id=self.session_id,
        )
