"""NVIDIA DeepStream SDK 8.0 GStreamer Pipeline Integration for LanePulse.

Conceptual Pipeline:
    Video source (RTSP / file)
      -> nvstreammux
      -> PGIE vehicle detector (nvinfer)
      -> NvDCF tracker (nvtracker)
      -> SGIE colour classifier (nvinfer)
      -> nvdsanalytics / custom line-crossing probe
      -> nvdsosd
      -> nvv4l2h264enc -> h264parse -> flvmux / rtspclientsink (MediaMTX)

NOTE: This module requires Linux with NVIDIA DeepStream SDK 8.0, GStreamer (`gi.repository.Gst`),
and `pyds` installed. When executed in an environment without DeepStream, it exits cleanly
without fabricating detections.
"""

import argparse
from pathlib import Path
import sys
import time
from typing import Any, Dict

import yaml

from pipeline.color_classifier import classify_vehicle_color
from pipeline.event_processor import AsyncEventDispatcher
from pipeline.line_counter import LineCounter


def load_pipeline_config(config_path: str) -> Dict[str, Any]:
    """Load YAML pipeline configuration."""
    with open(config_path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def check_deepstream_available() -> tuple[bool, str]:
    """Verify GStreamer and NVIDIA pyds bindings are importable."""
    try:
        import gi  # type: ignore

        gi.require_version("Gst", "1.0")
        from gi.repository import Gst  # type: ignore  # noqa: F401
        import pyds  # type: ignore  # noqa: F401

        return True, "NVIDIA DeepStream Python bindings (pyds + Gst) available."
    except Exception as exc:
        return (
            False,
            f"DeepStream SDK / pyds / GStreamer not available in this environment: {exc}",
        )


class DeepStreamVehiclePipeline:
    """Builds and runs the DeepStream 8.0 GStreamer pipeline with non-blocking event dispatch."""

    def __init__(self, config: Dict[str, Any]) -> None:
        self.config = config
        cam_cfg = config["camera"]
        line_cfg = config["line_crossing"]
        backend_cfg = config["backend"]

        self.camera_id = cam_cfg["camera_id"]
        self.lane_id = cam_cfg["lane_id"]
        self.session_id = cam_cfg["session_id"]
        self.class_id_map: Dict[int, str] = {
            int(k): str(v) for k, v in config["deepstream"]["class_id_map"].items()
        }

        self.line_counter = LineCounter(
            line_start=tuple(line_cfg["line_start"]),
            line_end=tuple(line_cfg["line_end"]),
            camera_id=self.camera_id,
            lane_id=self.lane_id,
            session_id=self.session_id,
            in_direction_sign=int(line_cfg.get("in_direction_sign", 1)),
            deadband_px=float(line_cfg.get("deadband_px", 12.0)),
            min_track_frames=int(line_cfg.get("min_track_frames", 3)),
        )

        self.dispatcher = AsyncEventDispatcher(
            events_url=backend_cfg["events_url"],
            telemetry_url=backend_cfg["telemetry_url"],
            timeout_sec=float(backend_cfg.get("request_timeout_sec", 3.0)),
        )
        self._frame_count = 0
        self._fps_timer = time.monotonic()

    def _osd_sink_pad_buffer_probe(self, pad, info, _u_data):
        """Extract DeepStream metadata (NvDsBatchMeta -> NvDsFrameMeta -> NvDsObjectMeta)."""
        import pyds  # type: ignore
        from gi.repository import Gst  # type: ignore

        gst_buffer = info.get_buffer()
        if not gst_buffer:
            return Gst.PadProbeReturn.OK

        batch_meta = pyds.gst_buffer_get_nvds_batch_meta(hash(gst_buffer))
        l_frame = batch_meta.frame_meta_list

        while l_frame is not None:
            try:
                frame_meta = pyds.NvDsFrameMeta.cast(l_frame.data)
            except StopIteration:
                break

            self._frame_count += 1
            l_obj = frame_meta.obj_meta_list

            # Optional RGBA frame surface extraction for HSV color fallback if SGIE not attached
            frame_rgb = None
            try:
                n_frame = pyds.get_nvds_buf_surface(hash(gst_buffer), frame_meta.batch_id)
                frame_rgb = n_frame[:, :, :3]
            except Exception:
                frame_rgb = None

            while l_obj is not None:
                try:
                    obj_meta = pyds.NvDsObjectMeta.cast(l_obj.data)
                except StopIteration:
                    break

                vehicle_class = self.class_id_map.get(obj_meta.class_id)
                if vehicle_class:
                    rect = obj_meta.rect_params
                    cx = rect.left + (rect.width / 2.0)
                    cy = rect.top + (rect.height / 2.0)

                    # Read SGIE colour classifier label if present, else HSV fallback
                    vehicle_color = self._extract_sgie_color(obj_meta)
                    if vehicle_color == "other" and frame_rgb is not None:
                        bbox = (
                            int(rect.left),
                            int(rect.top),
                            int(rect.left + rect.width),
                            int(rect.top + rect.height),
                        )
                        vehicle_color = classify_vehicle_color(frame_rgb, bbox)

                    # Check nvdsanalytics line-crossing metadata or LineCounter geometry
                    crossing = self.line_counter.update(str(obj_meta.object_id), (cx, cy))
                    if crossing is not None:
                        self.dispatcher.publish_crossing(
                            vehicle_id=crossing.vehicle_id,
                            camera_id=crossing.camera_id,
                            lane_id=crossing.lane_id,
                            session_id=crossing.session_id,
                            vehicle_class=vehicle_class,
                            vehicle_color=vehicle_color,
                            direction=crossing.direction,
                            confidence=float(obj_meta.confidence),
                            processing_mode="DEEPSTREAM",
                        )

                try:
                    l_obj = l_obj.next
                except StopIteration:
                    break

            elapsed = time.monotonic() - self._fps_timer
            if elapsed >= 5.0:
                fps = self._frame_count / elapsed
                self.dispatcher.send_fps_telemetry(fps)
                self._frame_count = 0
                self._fps_timer = time.monotonic()

            try:
                l_frame = l_frame.next
            except StopIteration:
                break

        return Gst.PadProbeReturn.OK

    @staticmethod
    def _extract_sgie_color(obj_meta) -> str:
        """Read secondary classifier (SGIE) label metadata when configured."""
        import pyds  # type: ignore

        l_cls = obj_meta.classifier_meta_list
        while l_cls is not None:
            try:
                cls_meta = pyds.NvDsClassifierMeta.cast(l_cls.data)
                l_lbl = cls_meta.label_info_list
                if l_lbl is not None:
                    label_info = pyds.NvDsLabelInfo.cast(l_lbl.data)
                    if label_info.result_label:
                        return str(label_info.result_label).strip().lower()
            except StopIteration:
                break
            try:
                l_cls = l_cls.next
            except StopIteration:
                break
        return "other"

    def run(self) -> None:
        """Construct and execute the GStreamer / DeepStream 8.0 pipeline."""
        import gi  # type: ignore

        gi.require_version("Gst", "1.0")
        from gi.repository import GLib, Gst  # type: ignore

        Gst.init(None)
        stream_cfg = self.config["streaming"]
        ds_cfg = self.config["deepstream"]

        pipeline = Gst.Pipeline.new("lanepulse-deepstream-pipeline")

        source = Gst.ElementFactory.make("uridecodebin", "uri-source")
        source.set_property("uri", stream_cfg["rtsp_input_uri"])

        streammux = Gst.ElementFactory.make("nvstreammux", "stream-muxer")
        streammux.set_property("width", int(stream_cfg.get("muxer_width", 1280)))
        streammux.set_property("height", int(stream_cfg.get("muxer_height", 720)))
        streammux.set_property("batch-size", 1)
        streammux.set_property(
            "batched-push-timeout", int(stream_cfg.get("batched_push_timeout_usec", 40000))
        )

        pgie = Gst.ElementFactory.make("nvinfer", "primary-vehicle-detector")
        pgie.set_property("config-file-path", ds_cfg["pgie_config"])

        tracker = Gst.ElementFactory.make("nvtracker", "nvdcf-tracker")
        tracker.set_property("ll-lib-file", ds_cfg["tracker_ll_lib"])
        tracker.set_property("ll-config-file", ds_cfg["tracker_config"])

        sgie = Gst.ElementFactory.make("nvinfer", "secondary-color-classifier")
        sgie.set_property("config-file-path", ds_cfg["sgie_color_config"])

        analytics = Gst.ElementFactory.make("nvdsanalytics", "line-analytics")
        analytics.set_property("config-file", ds_cfg["analytics_config"])

        nvvidconv = Gst.ElementFactory.make("nvvideoconvert", "nvvidconv")
        nvosd = Gst.ElementFactory.make("nvdsosd", "onscreendisplay")

        encoder_conv = Gst.ElementFactory.make("nvvideoconvert", "encoder-conv")
        encoder = Gst.ElementFactory.make("nvv4l2h264enc", "h264-encoder")
        h264parse = Gst.ElementFactory.make("h264parse", "h264-parser")
        sink = Gst.ElementFactory.make("rtspclientsink", "mediamtx-rtsp-sink")
        sink.set_property("location", stream_cfg["rtsp_output_uri"])

        elements = [
            source,
            streammux,
            pgie,
            tracker,
            sgie,
            analytics,
            nvvidconv,
            nvosd,
            encoder_conv,
            encoder,
            h264parse,
            sink,
        ]
        if any(el is None for el in elements):
            raise RuntimeError("One or more DeepStream/GStreamer elements could not be created.")

        for el in elements:
            pipeline.add(el)

        def on_pad_added(_src, new_pad):
            caps = new_pad.get_current_caps()
            if caps and caps.to_string().startswith("video/"):
                sink_pad = streammux.get_request_pad("sink_0")
                if sink_pad and not sink_pad.is_linked():
                    new_pad.link(sink_pad)

        source.connect("pad-added", on_pad_added)
        streammux.link(pgie)
        pgie.link(tracker)
        tracker.link(sgie)
        sgie.link(analytics)
        analytics.link(nvvidconv)
        nvvidconv.link(nvosd)
        nvosd.link(encoder_conv)
        encoder_conv.link(encoder)
        encoder.link(h264parse)
        h264parse.link(sink)

        osd_sink_pad = nvosd.get_static_pad("sink")
        osd_sink_pad.add_probe(Gst.PadProbeType.BUFFER, self._osd_sink_pad_buffer_probe, 0)

        self.dispatcher.start()
        loop = GLib.MainLoop()
        pipeline.set_state(Gst.State.PLAYING)
        try:
            loop.run()
        finally:
            pipeline.set_state(Gst.State.NULL)
            self.dispatcher.stop()


def main() -> int:
    parser = argparse.ArgumentParser(description="LanePulse DeepStream 8.0 Pipeline Runner")
    parser.add_argument(
        "--config",
        default=str(Path(__file__).resolve().parent / "config" / "config.yaml"),
        help="Path to pipeline config.yaml",
    )
    args = parser.parse_args()

    available, message = check_deepstream_available()
    if not available:
        print(f"[LanePulse DeepStream] {message}", file=sys.stderr)
        print(
            "DeepStream inference cannot run on this machine. "
            "Use DEMO mode or deploy on an NVIDIA GPU host with DeepStream SDK 8.0.",
            file=sys.stderr,
        )
        return 1

    config = load_pipeline_config(args.config)
    runner = DeepStreamVehiclePipeline(config)
    runner.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
