"""Unit tests for LanePulse computer vision geometry, tracking, and colour logic."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.color_classifier import classify_vehicle_color
from pipeline.line_counter import LineCounter
from pipeline.tracker import SimpleIoUTracker


def _make_rgb_canvas(width: int, height: int, bg: list[int], box: tuple[int, int, int, int], fg: list[int]):
    img = [[list(bg) for _ in range(width)] for _ in range(height)]
    x1, y1, x2, y2 = box
    for y in range(y1, y2):
        for x in range(x1, x2):
            img[y][x] = list(fg)
    return img


def test_line_counter_in_out_and_jitter_prevention():
    counter = LineCounter(
        line_start=(0, 200),
        line_end=(1000, 200),
        camera_id="CAM-01",
        lane_id="LANE-01",
        session_id="test-sess",
        in_direction_sign=1,
        deadband_px=10.0,
        min_track_frames=2,
    )

    # Vehicle 1 moves downward (y < 200 -> y > 200) => IN
    assert counter.update("1", (500, 170)) is None
    assert counter.update("1", (500, 195)) is None  # inside deadband
    c1 = counter.update("1", (500, 220))
    assert c1 is not None
    assert c1.direction == "IN"

    # Jitter back inside deadband and out to positive side => should NOT recount IN
    assert counter.update("1", (500, 195)) is None
    assert counter.update("1", (500, 218)) is None

    # Vehicle 2 moves upward (y > 200 -> y < 200) => OUT
    assert counter.update("2", (300, 240)) is None
    c2 = counter.update("2", (300, 175))
    assert c2 is not None
    assert c2.direction == "OUT"


def test_color_classifier_center_crop():
    red_img = _make_rgb_canvas(100, 100, [90, 90, 90], (30, 30, 70, 70), [220, 30, 30])
    assert classify_vehicle_color(red_img, (25, 25, 75, 75)) == "red"

    blue_img = _make_rgb_canvas(100, 100, [90, 90, 90], (30, 30, 70, 70), [30, 70, 220])
    assert classify_vehicle_color(blue_img, (25, 25, 75, 75)) == "blue"

    white_img = _make_rgb_canvas(100, 100, [90, 90, 90], (30, 30, 70, 70), [240, 240, 240])
    assert classify_vehicle_color(white_img, (25, 25, 75, 75)) == "white"


def test_iou_tracker_persists_id():
    tracker = SimpleIoUTracker(iou_threshold=0.3)
    t1 = tracker.update([((100, 100, 200, 200), "car", 0.9)])
    assert len(t1) == 1
    first_id = t1[0].track_id

    t2 = tracker.update([((110, 105, 210, 205), "car", 0.92)])
    assert len(t2) == 1
    assert t2[0].track_id == first_id
