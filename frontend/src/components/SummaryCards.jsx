import React from "react";
import { ArrowDownLeft, ArrowUpRight, Car, Gauge } from "lucide-react";

export default function SummaryCards({ summary, density, loading }) {
  const densityLevel = density?.density_level || "LOW";
  const densityClass =
    densityLevel === "HIGH"
      ? "density-high"
      : densityLevel === "MODERATE"
      ? "density-moderate"
      : "density-low";

  return (
    <section className="summary-grid" aria-label="Traffic Summary Metrics">
      <div className="metric-card">
        <div className="metric-head">
          <span>Total Vehicles</span>
          <Car size={18} className="icon-blue" />
        </div>
        <div className="metric-value">
          {loading ? "—" : summary?.total_vehicles ?? 0}
        </div>
        <div className="metric-sub">
          Net Flow: {summary?.net_flow >= 0 ? `+${summary?.net_flow ?? 0}` : summary?.net_flow}
          {summary?.busiest_lane ? ` • Busiest: ${summary.busiest_lane}` : ""}
        </div>
      </div>

      <div className="metric-card">
        <div className="metric-head">
          <span>IN Count (Inbound)</span>
          <ArrowDownLeft size={18} className="icon-green" />
        </div>
        <div className="metric-value text-green">
          {loading ? "—" : summary?.in_count ?? 0}
        </div>
        <div className="metric-sub">
          {summary?.peak_hour
            ? `Peak Hour: ${summary.peak_hour} (${summary.peak_hour_count} events)`
            : "No peak hour recorded yet"}
        </div>
      </div>

      <div className="metric-card">
        <div className="metric-head">
          <span>OUT Count (Outbound)</span>
          <ArrowUpRight size={18} className="icon-amber" />
        </div>
        <div className="metric-value text-amber">
          {loading ? "—" : summary?.out_count ?? 0}
        </div>
        <div className="metric-sub">
          DEMO: {summary?.demo_events_count ?? 0} • DeepStream: {summary?.deepstream_events_count ?? 0}
        </div>
      </div>

      <div className="metric-card">
        <div className="metric-head">
          <span>Traffic Density</span>
          <Gauge size={18} className="icon-purple" />
        </div>
        <div className="metric-value-row">
          <span className={`density-pill ${densityClass}`}>{densityLevel}</span>
          <span className="density-rate">
            {density ? `${density.events_per_minute} veh/min` : "0 veh/min"}
          </span>
        </div>
        <div className="metric-sub" title={density?.formula_explanation || ""}>
          {density
            ? `${density.recent_event_count} events in last ${density.window_minutes}m`
            : "Waiting for recent events"}
        </div>
      </div>
    </section>
  );
}
