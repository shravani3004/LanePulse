"""Standalone DEMO mode event generator for LanePulse.

Sends explicitly labelled `processing_mode="DEMO"` vehicle crossing events
to the FastAPI backend API for testing and viva demonstrations when NVIDIA
DeepStream is not present.
"""

import argparse
from datetime import datetime, timedelta, timezone
import random
import time
import uuid

import httpx

CLASSES = ["car", "bus", "truck", "motorcycle"]
CLASS_WEIGHTS = [0.62, 0.11, 0.15, 0.12]
COLORS = ["white", "black", "silver", "grey", "red", "blue", "other"]
COLOR_WEIGHTS = [0.26, 0.21, 0.16, 0.13, 0.10, 0.09, 0.05]
DIRECTIONS = ["IN", "OUT"]
CAMERAS = ["CAM-01", "CAM-02"]
LANES = ["LANE-01", "LANE-02"]


def build_demo_event(session_id: str, vehicle_num: int, timestamp: datetime) -> dict:
    return {
        "vehicle_id": str(vehicle_num),
        "session_id": session_id,
        "camera_id": random.choice(CAMERAS),
        "lane_id": random.choice(LANES),
        "vehicle_class": random.choices(CLASSES, weights=CLASS_WEIGHTS, k=1)[0],
        "vehicle_color": random.choices(COLORS, weights=COLOR_WEIGHTS, k=1)[0],
        "direction": random.choice(DIRECTIONS),
        "confidence": round(random.uniform(0.79, 0.98), 2),
        "crossing_timestamp": timestamp.isoformat(),
        "processing_mode": "DEMO",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="LanePulse DEMO Event Generator")
    parser.add_argument("--api-url", default="http://localhost:8000/api/events")
    parser.add_argument("--count", type=int, default=20, help="Number of DEMO events to emit")
    parser.add_argument("--interval", type=float, default=0.15, help="Delay between events (sec)")
    parser.add_argument("--spread-hours", type=int, default=5, help="Spread timestamps across past N hours")
    args = parser.parse_args()

    session_id = f"demo-cli-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc)

    print(f"[DEMO] Emitting {args.count} labelled DEMO events to {args.api_url} (session={session_id})")
    with httpx.Client(timeout=5.0) as client:
        for i in range(args.count):
            if i < max(4, args.count // 3):
                ts = now - timedelta(seconds=random.randint(5, 180))
            else:
                ts = now - timedelta(hours=random.randint(0, args.spread_hours), minutes=random.randint(0, 55))

            payload = build_demo_event(session_id, 5000 + i, ts)
            resp = client.post(args.api_url, json=payload)
            resp.raise_for_status()
            print(
                f"  [{i + 1}/{args.count}] {payload['camera_id']}/{payload['lane_id']} "
                f"{payload['direction']} {payload['vehicle_color']} {payload['vehicle_class']} "
                f"-> {resp.json()['status']}"
            )
            if args.interval > 0:
                time.sleep(args.interval)

    print("[DEMO] Completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
