"""Lightweight IoU-based vehicle tracker for local/non-DeepStream testing.

In DeepStream mode, NVIDIA NvDCF (`nvtracker`) assigns persistent `object_id` values.
This module provides a pure-Python fallback tracker with the same TrackedObject shape.
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple


BBox = Tuple[float, float, float, float]  # (x1, y1, x2, y2)


@dataclass
class TrackedObject:
    """Represents a tracked vehicle across consecutive frames."""

    track_id: int
    bbox: BBox
    vehicle_class: str
    confidence: float
    missed_frames: int = 0

    @property
    def centroid(self) -> Tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def compute_iou(box_a: BBox, box_b: BBox) -> float:
    """Compute Intersection-over-Union between two bounding boxes."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b

    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)

    inter_w = max(0.0, ix2 - ix1)
    inter_h = max(0.0, iy2 - iy1)
    inter_area = inter_w * inter_h
    if inter_area <= 0.0:
        return 0.0

    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union_area = area_a + area_b - inter_area
    return inter_area / union_area if union_area > 0 else 0.0


class SimpleIoUTracker:
    """Assigns persistent integer IDs using greedy IoU matching."""

    def __init__(self, iou_threshold: float = 0.3, max_missed: int = 10) -> None:
        self.iou_threshold = iou_threshold
        self.max_missed = max_missed
        self._next_id = 1
        self._tracks: Dict[int, TrackedObject] = {}

    def update(self, detections: List[Tuple[BBox, str, float]]) -> List[TrackedObject]:
        """Match current frame detections [(bbox, class_name, confidence)] to active tracks."""
        unmatched_tracks = set(self._tracks.keys())
        active: List[TrackedObject] = []

        for bbox, cls_name, conf in detections:
            best_id = None
            best_iou = self.iou_threshold

            for tid in unmatched_tracks:
                iou = compute_iou(self._tracks[tid].bbox, bbox)
                if iou > best_iou:
                    best_iou = iou
                    best_id = tid

            if best_id is not None:
                track = self._tracks[best_id]
                track.bbox = bbox
                track.vehicle_class = cls_name
                track.confidence = conf
                track.missed_frames = 0
                unmatched_tracks.remove(best_id)
                active.append(track)
            else:
                new_id = self._next_id
                self._next_id += 1
                track = TrackedObject(
                    track_id=new_id,
                    bbox=bbox,
                    vehicle_class=cls_name,
                    confidence=conf,
                )
                self._tracks[new_id] = track
                active.append(track)

        for tid in list(unmatched_tracks):
            self._tracks[tid].missed_frames += 1
            if self._tracks[tid].missed_frames > self.max_missed:
                del self._tracks[tid]

        return active
