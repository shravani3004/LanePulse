import React, { useEffect, useState } from "react";
import { Activity, Camera, Radio, ShieldAlert } from "lucide-react";

export default function HeaderBar({
  health,
  cameras,
  selectedCamera,
  onCameraChange,
}) {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const mode = health?.processing_mode || "DEMO";
  const isDemo = mode === "DEMO";
  const isHealthy = health?.status === "healthy";

  return (
    <header className="header-bar">
      <div className="header-brand">
        <div className="brand-icon">
          <Radio size={20} />
        </div>
        <div>
          <div className="brand-title-row">
            <h1>LanePulse</h1>
            <span className="brand-subtitle">Traffic Operations &amp; Analytics</span>
          </div>
          <div className="brand-meta">
            <span className={`status-pill ${isHealthy ? "status-ok" : "status-warn"}`}>
              <Activity size={13} />
              {isHealthy ? "API Connected" : "API Degraded / Offline"}
            </span>
            <span className={`mode-badge ${isDemo ? "mode-demo" : "mode-ds"}`}>
              {isDemo && <ShieldAlert size={13} />}
              MODE: {isDemo ? "DEMO (Simulated Data)" : "DEEPSTREAM (Live AI)"}
            </span>
          </div>
        </div>
      </div>

      <div className="header-controls">
        <label className="camera-select-wrap">
          <Camera size={15} />
          <span>Camera</span>
          <select
            value={selectedCamera}
            onChange={(e) => onCameraChange(e.target.value)}
            aria-label="Select camera"
          >
            <option value="ALL">All Cameras</option>
            {cameras.map((cam) => (
              <option key={cam} value={cam}>
                {cam}
              </option>
            ))}
          </select>
        </label>

        <div className="clock-box">
          <span className="clock-date">
            {now.toLocaleDateString(undefined, {
              weekday: "short",
              year: "numeric",
              month: "short",
              day: "numeric",
            })}
          </span>
          <span className="clock-time">{now.toLocaleTimeString()}</span>
        </div>
      </div>
    </header>
  );
}
