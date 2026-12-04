# DeepStream Model Assets Directory

Place your TensorRT / ONNX models and label files here before launching `pipeline/deepstream_pipeline.py`:

1. **Primary Vehicle Detector (PGIE)**
   - `vehicle_detector.onnx` (e.g., NVIDIA TrafficCamNet or YOLOv8 exported to ONNX with classes: `car`, `motorcycle`, `bus`, `truck`)
   - `vehicle_labels.txt`

2. **Secondary Colour Classifier (SGIE - Optional)**
   - `vehicle_color_classifier.onnx` (ResNet/MobileNet colour classifier trained on `white`, `black`, `silver`, `grey`, `red`, `blue`, `other`)
   - `color_labels.txt`
   - If no SGIE model is provided, `pipeline/color_classifier.py` provides an HSV center-crop colour estimator fallback.

> **Note:** Model binaries are intentionally excluded from Git and are not auto-downloaded.
