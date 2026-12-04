import React from "react";
import { ChevronLeft, ChevronRight, Table } from "lucide-react";

const COLOR_DOT_MAP = {
  white: "#f8fafc",
  black: "#1e293b",
  silver: "#cbd5e1",
  grey: "#64748b",
  red: "#ef4444",
  blue: "#3b82f6",
  other: "#a855f7",
};

export default function EventsTable({
  eventsPage,
  loading,
  page,
  onPageChange,
}) {
  const items = eventsPage?.items || [];
  const total = eventsPage?.total || 0;
  const totalPages = eventsPage?.total_pages || 1;

  return (
    <section className="card table-card" aria-label="Recent Vehicle Events">
      <div className="panel-header">
        <div className="panel-title-group">
          <Table size={18} />
          <h2>Recent Vehicle Crossings</h2>
          <span className="tag-muted">{total} total records</span>
        </div>

        <div className="pagination-controls">
          <button
            type="button"
            className="btn-secondary btn-sm"
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
          >
            <ChevronLeft size={15} />
            Prev
          </button>
          <span className="page-indicator">
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            className="btn-secondary btn-sm"
            disabled={page >= totalPages}
            onClick={() => onPageChange(page + 1)}
          >
            Next
            <ChevronRight size={15} />
          </button>
        </div>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Vehicle ID</th>
              <th>Camera / Lane</th>
              <th>Vehicle Class</th>
              <th>Colour</th>
              <th>Direction</th>
              <th>Confidence</th>
              <th>Mode</th>
              <th>Timestamp</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={8} className="table-empty">
                  Loading vehicle crossing events...
                </td>
              </tr>
            ) : items.length === 0 ? (
              <tr>
                <td colSpan={8} className="table-empty">
                  No vehicle events match the current filters. Generate DEMO events or start the pipeline to see records.
                </td>
              </tr>
            ) : (
              items.map((ev) => (
                <tr key={ev.id}>
                  <td className="mono">#{ev.vehicle_id}</td>
                  <td>
                    <span className="cam-lane">
                      {ev.camera_id} / {ev.lane_id}
                    </span>
                  </td>
                  <td className="cap">{ev.vehicle_class}</td>
                  <td>
                    <span className="color-cell">
                      <span
                        className="color-dot"
                        style={{
                          backgroundColor: COLOR_DOT_MAP[ev.vehicle_color] || "#a855f7",
                        }}
                      />
                      <span className="cap">{ev.vehicle_color}</span>
                    </span>
                  </td>
                  <td>
                    <span
                      className={`dir-badge ${
                        ev.direction === "IN" ? "dir-in" : "dir-out"
                      }`}
                    >
                      {ev.direction}
                    </span>
                  </td>
                  <td className="mono">{(ev.confidence * 100).toFixed(1)}%</td>
                  <td>
                    <span
                      className={`source-badge ${
                        ev.processing_mode === "DEMO" ? "source-demo" : "source-ds"
                      }`}
                    >
                      {ev.processing_mode}
                    </span>
                  </td>
                  <td className="mono">
                    {new Date(ev.crossing_timestamp).toLocaleString()}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
