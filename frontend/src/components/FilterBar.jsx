import React from "react";
import { Download, Filter, RefreshCw, RotateCcw } from "lucide-react";

export default function FilterBar({
  filters,
  onFilterChange,
  onReset,
  onRefresh,
  csvUrl,
  refreshing,
}) {
  return (
    <section className="filter-bar card" aria-label="Event Filters">
      <div className="filter-title">
        <Filter size={16} />
        <span>Filter Events &amp; Analytics</span>
      </div>

      <div className="filter-controls">
        <label className="filter-field">
          <span>Date</span>
          <input
            type="date"
            value={filters.date}
            onChange={(e) => onFilterChange("date", e.target.value)}
          />
        </label>

        <label className="filter-field">
          <span>Direction</span>
          <select
            value={filters.direction}
            onChange={(e) => onFilterChange("direction", e.target.value)}
          >
            <option value="ALL">All Directions</option>
            <option value="IN">IN (Inbound)</option>
            <option value="OUT">OUT (Outbound)</option>
          </select>
        </label>

        <label className="filter-field">
          <span>Vehicle Class</span>
          <select
            value={filters.vehicle_class}
            onChange={(e) => onFilterChange("vehicle_class", e.target.value)}
          >
            <option value="ALL">All Classes</option>
            <option value="car">Car</option>
            <option value="bus">Bus</option>
            <option value="truck">Truck</option>
            <option value="motorcycle">Motorcycle</option>
          </select>
        </label>

        <label className="filter-field">
          <span>Vehicle Colour</span>
          <select
            value={filters.vehicle_color}
            onChange={(e) => onFilterChange("vehicle_color", e.target.value)}
          >
            <option value="ALL">All Colours</option>
            <option value="white">White</option>
            <option value="black">Black</option>
            <option value="silver">Silver</option>
            <option value="grey">Grey</option>
            <option value="red">Red</option>
            <option value="blue">Blue</option>
            <option value="other">Other</option>
          </select>
        </label>

        <div className="filter-actions">
          <button
            type="button"
            className="btn-secondary"
            onClick={onReset}
            title="Reset filters"
          >
            <RotateCcw size={15} />
            Reset
          </button>

          <button
            type="button"
            className="btn-secondary"
            onClick={onRefresh}
            disabled={refreshing}
          >
            <RefreshCw size={15} className={refreshing ? "spin" : ""} />
            Refresh
          </button>

          <a
            href={csvUrl}
            className="btn-primary"
            download="lanepulse_events.csv"
          >
            <Download size={15} />
            Export CSV
          </a>
        </div>
      </div>
    </section>
  );
}
