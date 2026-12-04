#!/usr/bin/env bash
set -euo pipefail

VIDEO_PATH="${1:-data/videos/sample_traffic.mp4}"
RTSP_URL="${RTSP_INPUT_URL:-rtsp://localhost:8554/traffic_in}"

if [ ! -f "$VIDEO_PATH" ]; then
  echo "Error: Video file not found at $VIDEO_PATH" >&2
  exit 1
fi

echo "Publishing $VIDEO_PATH as simulated live RTSP stream -> $RTSP_URL"
ffmpeg -re -stream_loop -1 -i "$VIDEO_PATH" \
  -c:v libx264 -preset veryfast -tune zerolatency -pix_fmt yuv420p \
  -f rtsp -rtsp_transport tcp "$RTSP_URL"
