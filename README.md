<img width="1920" height="1020" alt="2026-12-04 (3)" src="https://github.com/user-attachments/assets/ef8b6c45-8355-48ca-bb4b-c7aa3de2ae01" /># LanePulse – Real-Time Vehicle Analytics Pipeline

## Project Overview

LanePulse is a real-time vehicle analytics project developed as part of a technical assignment. The main objective is to detect vehicles from traffic videos, identify their approximate colours, and display the processed video through a web-based dashboard.

The project uses YOLOv8 for vehicle detection, OpenCV for image processing, and FFmpeg with MediaMTX for video streaming. FastAPI handles backend operations, while PostgreSQL is used to store vehicle event records.

## Key Features

- **Vehicle Detection:** Detects cars, motorcycles, buses and trucks using YOLOv8.
- **Vehicle Colour Classification:** Estimates vehicle colours using HSV-based image processing.
- **Video Processing:** Generates annotated traffic videos with vehicle labels and bounding boxes.
- **Video Streaming:** Uses FFmpeg and MediaMTX to stream processed videos through RTSP and HLS.
- **Web Dashboard:** React-based interface for viewing video streams and traffic information.
- **Video Upload:** Allows users to select and preview local video files.
- **Backend API:** FastAPI provides REST API endpoints.
- **Database:** PostgreSQL stores vehicle event records.

## Technologies Used

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| Object Detection | YOLOv8, Ultralytics |
| Image Processing | OpenCV |
| Video Streaming | FFmpeg, MediaMTX |
| Database | PostgreSQL |
| Testing | Pytest |
| Tools | Git, GitHub, Docker, VS Code |

## System Architecture

```text
Traffic Video
     |
     v
YOLOv8 Vehicle Detection
     |
     v
OpenCV Colour Classification
     |
     v
Annotated Video Output
     |
     v
FFmpeg + MediaMTX
     |
     v
RTSP / HLS Video Stream
     |
     v
React Dashboard

FastAPI Backend
     |
     v
PostgreSQL Database
```

## Project Structure

```text
LanePulse/
│
├── backend/
│   ├── app/
│   └── tests/
│
├── frontend/
│   └── src/
│       └── components/
│
├── pipeline/
│   ├── video_input/
│   ├── tests/
│   ├── color_classifier.py
│   └── yolo_color_detection.py
│
├── mediamtx/
│
├── docker-compose.yml
├── yolov8n.pt
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/shravani3004/LanePulse.git
cd LanePulse
```

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment.

**Windows:**
```powershell
.venv\Scripts\activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Start the backend server:

```bash
uvicorn app.main:app --reload
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

### 4. Access the Application

- Dashboard: http://localhost:5173
- Backend API: http://127.0.0.1:8000
- API Documentation: http://127.0.0.1:8000/docs

### 5. Video Streaming

MediaMTX and FFmpeg are used to publish and stream the processed video through RTSP and HLS.

## Current Implementation Status

The following features are currently implemented and tested:

- YOLOv8-based vehicle detection from traffic videos.
- Approximate vehicle colour classification using OpenCV.
- Annotated video generation with bounding boxes and labels.
- RTSP and HLS streaming using FFmpeg and MediaMTX.
- React dashboard with video stream display and local video preview.
- FastAPI backend connected to PostgreSQL.
- Demo vehicle event generation and database storage.
- Backend and pipeline tests.

**Implementation limitations:**

- DeepStream integration has not been completed.
- Vehicle tracking and direction counting are not yet fully connected to the YOLO detection pipeline.
- PostgreSQL currently stores demo-generated vehicle events rather than actual events directly from YOLO processing.
- Uploaded videos currently support browser preview; automatic YOLO processing of newly uploaded videos is not implemented.

##ScreenShots

1. LanePulse Dashboard
   <img width="1920" height="1020" alt="Dashboard" src="https://github.com/user-attachments/assets/0b5cd3b2-a050-4164-a653-86a2d00a3f33" />
   
2. YOLO Vehicle Detection
   <img width="1920" height="869" alt="Yolo Vehical" src="https://github.com/user-attachments/assets/2f529dbd-afb6-4a61-be2a-7db154a367c1" />

3. PostgreSQL Database Records
   <img width="1920" height="866" alt="2026-12-04 (1)" src="https://github.com/user-attachments/assets/114a98cb-d6f0-4d78-810f-564ca09f2b05" />
   <img width="1920" height="866" alt="2026-12-04 (2)" src="https://github.com/user-attachments/assets/baffe74e-c69e-4506-bab9-df68d66f8c16" />

4. Rest API
   <img width="1920" height="872" alt="2026-12-04 (4)" src="https://github.com/user-attachments/assets/0297fd11-dfd4-43d4-89b5-db33cd56a5c5" />

## Conclusion

LanePulse demonstrates how computer vision, video streaming, backend APIs, databases and frontend technologies can be combined to develop a vehicle analytics application. The project helped me understand the practical implementation of vehicle detection and video processing using Python and web technologies.

## Author

**MCA Student Project**

GitHub: [shravani3004](https://github.com/shravani3004)

**Project Repository:** [LanePulse](https://github.com/shravani3004/LanePulse)

---

*LanePulse – Real-Time Vehicle Analytics Pipeline*
