
import cv2
from ultralytics import YOLO
from color_classifier import classify_vehicle_color

VIDEO_PATH = "pipeline/video_input/traffic.mp4"
MODEL_PATH = "yolov8n.pt"
OUTPUT_PATH = "runs/detect/lane_pulse_color.mp4"

model = YOLO(MODEL_PATH)

cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    raise RuntimeError(f"Cannot open video: {VIDEO_PATH}")

fps = cap.get(cv2.CAP_PROP_FPS) or 25
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

writer = cv2.VideoWriter(
    OUTPUT_PATH,
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (width, height)
)

if not writer.isOpened():
    raise RuntimeError("Could not create output video")

vehicle_names = {
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck"
}

frame_number = 0

while True:
    success, frame = cap.read()

    if not success:
        break

    frame_number += 1

    results = model.predict(
        frame,
        conf=0.35,
        classes=[2, 3, 5, 7],
        imgsz=640,
        verbose=False
    )

    for result in results:
        if result.boxes is None:
            continue

        for box in result.boxes:
            class_id = int(box.cls[0])
            vehicle = vehicle_names.get(class_id, "Vehicle")

            x1, y1, x2, y2 = map(
                int, box.xyxy[0].tolist()
            )

            # YOLO returns BGR frames; classifier expects RGB.
            frame_rgb = cv2.cvtColor(
                frame, cv2.COLOR_BGR2RGB
            )

            color = classify_vehicle_color(
                frame_rgb, (x1, y1, x2, y2)
            )

            label = f"{vehicle} | {color.title()}"

            cv2.rectangle(
                frame, (x1, y1), (x2, y2),
                (0, 255, 0), 2
            )

            cv2.putText(
                frame, label,
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (0, 255, 0), 2
            )

    writer.write(frame)

    if frame_number % 50 == 0:
        print(f"Processed {frame_number} frames")

cap.release()
writer.release()

print(f"Colour detection video saved: {OUTPUT_PATH}")
