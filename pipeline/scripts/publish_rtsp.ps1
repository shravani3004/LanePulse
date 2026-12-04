param(
    [string]$VideoPath = "data\videos\sample_traffic.mp4",
    [string]$RtspUrl = "rtsp://localhost:8554/traffic_in"
)

if (-not (Test-Path $VideoPath)) {
    Write-Error "Video file not found at $VideoPath"
    exit 1
}

Write-Host "Publishing $VideoPath to $RtspUrl ..."
ffmpeg -re -stream_loop -1 -i $VideoPath `
  -c:v libx264 -preset veryfast -tune zerolatency -pix_fmt yuv420p `
  -f rtsp -rtsp_transport tcp $RtspUrl
