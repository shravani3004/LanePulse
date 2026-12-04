
import React, { useEffect, useRef, useState } from "react";
import Hls from "hls.js";
import {
  Cpu,
  Database,
  PlayCircle,
  ServerCrash,
  Video,
  VideoOff,
  Upload,
} from "lucide-react";

export default function VideoMonitorPanel({
  health,
  selectedCamera,
  onSimulateDemo,
  simulating,
}) {
  const videoRef = useRef(null);
  const [streamKind, setStreamKind] = useState("annotated");
  const [streamState, setStreamState] = useState("checking");
  const [uploadedVideoUrl, setUploadedVideoUrl] = useState(null);
  const [uploadedVideoName, setUploadedVideoName] = useState("");

  const isDemo = (health?.processing_mode || "DEMO") === "DEMO";

  const annotatedUrl =
    health?.stream_urls?.hls_annotated ||
    import.meta.env.VITE_HLS_ANNOTATED_URL ||
    "http://localhost:8888/traffic_annotated/index.m3u8";

  const inputUrl =
    health?.stream_urls?.hls_input ||
    import.meta.env.VITE_HLS_INPUT_URL ||
    "http://localhost:8888/traffic_in/index.m3u8";

  const activeUrl =
    streamKind === "annotated" ? annotatedUrl : inputUrl;

  // Play uploaded local video or the selected HLS stream
  useEffect(() => {
    const videoEl = videoRef.current;
    if (!videoEl) return;

    setStreamState("checking");
    let hls = null;

    // Local video upload
    if (uploadedVideoUrl) {
      videoEl.src = uploadedVideoUrl;
      videoEl.onloadedmetadata = () => {
        setStreamState("playing");
        videoEl.play().catch(() => { });
      };
      videoEl.onerror = () => setStreamState("unavailable");
      videoEl.load();

      return () => {
        videoEl.pause();
        videoEl.onloadedmetadata = null;
        videoEl.onerror = null;
        videoEl.removeAttribute("src");
        videoEl.load();
      };
    }

    // MediaMTX HLS stream
    if (!activeUrl) {
      setStreamState("unavailable");
      return;
    }

    videoEl.removeAttribute("src");
    videoEl.load();

    if (Hls.isSupported()) {
      hls = new Hls({
        enableWorker: true,
        manifestLoadingMaxRetry: 1,
        levelLoadingMaxRetry: 1,
      });

      hls.loadSource(activeUrl);
      hls.attachMedia(videoEl);

      hls.on(Hls.Events.MANIFEST_PARSED, () => {
        setStreamState("playing");
        videoEl.play().catch(() => { });
      });

      hls.on(Hls.Events.ERROR, (_event, data) => {
        if (data.fatal) {
          setStreamState("unavailable");
          hls.destroy();
          hls = null;
        }
      });
    } else if (
      videoEl.canPlayType("application/vnd.apple.mpegurl")
    ) {
      videoEl.src = activeUrl;
      videoEl.onloadedmetadata = () => setStreamState("playing");
      videoEl.onerror = () => setStreamState("unavailable");
    } else {
      setStreamState("unavailable");
    }

    return () => {
      if (hls) hls.destroy();
      videoEl.onloadedmetadata = null;
      videoEl.onerror = null;
    };
  }, [activeUrl, uploadedVideoUrl]);

  // Release the previous local video URL
  useEffect(() => {
    return () => {
      if (uploadedVideoUrl) {
        URL.revokeObjectURL(uploadedVideoUrl);
      }
    };
  }, [uploadedVideoUrl]);

  const handleVideoUpload = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith("video/")) {
      alert("Please select a valid video file.");
      event.target.value = "";
      return;
    }

    const url = URL.createObjectURL(file);
    setUploadedVideoUrl(url);
    setUploadedVideoName(file.name);
  };

  const returnToLiveStream = () => {
    setUploadedVideoUrl(null);
    setUploadedVideoName("");
  };

  return (
    <section className="monitor-panel card">
      <div className="panel-header">
        <div className="panel-title-group">
          <Video size={18} />
          <h2>Live Camera &amp; Pipeline Monitor</h2>
          <span className="tag-muted">
            {selectedCamera === "ALL"
              ? "CAM-01 / CAM-02"
              : selectedCamera}
          </span>
        </div>

        <div className="stream-toggle">
          <button
            type="button"
            className={`btn-tab ${!uploadedVideoUrl && streamKind === "annotated"
                ? "active"
                : ""
              }`}
            onClick={() => {
              returnToLiveStream();
              setStreamKind("annotated");
            }}
          >
            Annotated Output
          </button>

          <button
            type="button"
            className={`btn-tab ${!uploadedVideoUrl && streamKind === "input"
                ? "active"
                : ""
              }`}
            onClick={() => {
              returnToLiveStream();
              setStreamKind("input");
            }}
          >
            Raw Input Stream
          </button>
        </div>
      </div>

      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "12px",
          flexWrap: "wrap",
          padding: "12px 0",
        }}
      >
        <label
          className="btn-tab"
          style={{
            cursor: "pointer",
            display: "inline-flex",
            alignItems: "center",
            gap: "7px",
          }}
        >
          <Upload size={16} />
          Choose Video
          <input
            type="file"
            accept="video/*"
            onChange={handleVideoUpload}
            style={{ display: "none" }}
          />
        </label>

        {uploadedVideoUrl && (
          <>
            <span className="tag-muted">
              {uploadedVideoName}
            </span>
            <button
              type="button"
              className="btn-tab active"
              onClick={returnToLiveStream}
            >
              Return to Live Stream
            </button>
          </>
        )}
      </div>

      <div className="video-stage">
        <video
          ref={videoRef}
          className={`hls-video ${streamState === "playing" ? "visible" : "hidden"
            }`}
          controls
          muted
          playsInline
        />

        {streamState !== "playing" && (
          <div className="video-unavailable">
            <VideoOff size={36} className="icon-muted" />

            <h3>
              {streamState === "checking"
                ? "Loading Video..."
                : "Video Stream Unavailable"}
            </h3>

            <p>
              {uploadedVideoUrl
                ? "Unable to play this file. Try an MP4 or WebM video."
                : isDemo
                  ? "Running in DEMO mode. Select a local video or start your MediaMTX stream."
                  : "MediaMTX HLS stream is unreachable. Check MediaMTX and FFmpeg."}
            </p>

            {!uploadedVideoUrl && (
              <>
                <code className="stream-url-code">
                  {activeUrl}
                </code>

                {isDemo && (
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={onSimulateDemo}
                    disabled={simulating}
                  >
                    <PlayCircle size={16} />
                    {simulating
                      ? "Generating DEMO Events..."
                      : "Generate 12 DEMO Events"}
                  </button>
                )}
              </>
            )}
          </div>
        )}
      </div>

      <div className="health-strip">
        <div className="health-item">
          <Database size={15} />
          <span>
            DB:{" "}
            <strong>
              {health?.database_connected
                ? `Connected (${health.database_dialect})`
                : "Disconnected"}
            </strong>
          </span>
        </div>

        <div className="health-item">
          <Cpu size={15} />
          <span>
            Worker:{" "}
            <strong>
              {health?.worker_running ? "Running" : "Stopped"}
            </strong>{" "}
            | Queue:{" "}
            <strong>
              {health?.queue_size ?? 0}/
              {health?.queue_capacity ?? 0}
            </strong>
          </span>
        </div>

        <div className="health-item">
          <ServerCrash size={15} />
          <span>
            FPS:{" "}
            <strong>
              {health?.pipeline_fps != null
                ? health.pipeline_fps.toFixed(1)
                : "N/A (No live video)"}
            </strong>{" "}
            | Duplicates Blocked:{" "}
            <strong>
              {health?.total_duplicates_skipped ?? 0}
            </strong>
          </span>
        </div>
      </div>
    </section>
  );
}
