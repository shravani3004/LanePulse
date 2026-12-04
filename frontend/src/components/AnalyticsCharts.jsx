import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const CLASS_COLORS = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899"];

const VEHICLE_COLOR_SWATCH = {
  white: "#e2e8f0",
  black: "#334155",
  silver: "#94a3b8",
  grey: "#64748b",
  red: "#ef4444",
  blue: "#3b82f6",
  other: "#a855f7",
};

const DIRECTION_COLORS = {
  IN: "#10b981",
  OUT: "#f59e0b",
};

function ChartEmptyState({ message }) {
  return <div className="chart-empty">{message}</div>;
}

export default function AnalyticsCharts({
  directions,
  colors,
  classes,
  hourly,
  loading,
}) {
  return (
    <section className="charts-grid" aria-label="Traffic Analytics Charts">
      {/* 1. Hourly Traffic Pattern */}
      <div className="card chart-card">
        <div className="chart-header">
          <h3>Hourly Traffic Pattern (IN vs OUT)</h3>
          <span className="chart-caption">UTC hourly buckets</span>
        </div>
        <div className="chart-body">
          {loading ? (
            <ChartEmptyState message="Loading hourly traffic..." />
          ) : hourly.length === 0 ? (
            <ChartEmptyState message="No hourly events recorded yet." />
          ) : (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={hourly}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="hour" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "8px",
                    color: "#f8fafc",
                  }}
                />
                <Legend />
                <Bar dataKey="in_count" name="IN" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="out_count" name="OUT" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* 2. IN vs OUT Comparison */}
      <div className="card chart-card">
        <div className="chart-header">
          <h3>IN vs OUT Flow Comparison</h3>
          <span className="chart-caption">Direction split</span>
        </div>
        <div className="chart-body">
          {loading ? (
            <ChartEmptyState message="Loading direction split..." />
          ) : directions.length === 0 ? (
            <ChartEmptyState message="No direction data recorded yet." />
          ) : (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={directions}
                  dataKey="count"
                  nameKey="label"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={88}
                  paddingAngle={4}
                  label={({ label, percentage }) => `${label}: ${percentage}%`}
                >
                  {directions.map((entry) => (
                    <Cell
                      key={entry.label}
                      fill={DIRECTION_COLORS[entry.label] || "#3b82f6"}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "8px",
                    color: "#f8fafc",
                  }}
                />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* 3. Vehicle Colour Distribution */}
      <div className="card chart-card">
        <div className="chart-header">
          <h3>Vehicle Colour Distribution</h3>
          <span className="chart-caption">Approximate vehicle paint colour</span>
        </div>
        <div className="chart-body">
          {loading ? (
            <ChartEmptyState message="Loading colour distribution..." />
          ) : colors.length === 0 ? (
            <ChartEmptyState message="No colour statistics recorded yet." />
          ) : (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={colors} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                <YAxis
                  type="category"
                  dataKey="label"
                  stroke="#94a3b8"
                  fontSize={12}
                  width={70}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "8px",
                    color: "#f8fafc",
                  }}
                />
                <Bar dataKey="count" name="Vehicles" radius={[0, 4, 4, 0]}>
                  {colors.map((entry) => (
                    <Cell
                      key={entry.label}
                      fill={VEHICLE_COLOR_SWATCH[entry.label] || "#64748b"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* 4. Vehicle Class Distribution */}
      <div className="card chart-card">
        <div className="chart-header">
          <h3>Vehicle Class Distribution</h3>
          <span className="chart-caption">Car, Bus, Truck, Motorcycle</span>
        </div>
        <div className="chart-body">
          {loading ? (
            <ChartEmptyState message="Loading class distribution..." />
          ) : classes.length === 0 ? (
            <ChartEmptyState message="No vehicle class statistics yet." />
          ) : (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={classes}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="label" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "8px",
                    color: "#f8fafc",
                  }}
                />
                <Bar dataKey="count" name="Count" radius={[4, 4, 0, 0]}>
                  {classes.map((entry, idx) => (
                    <Cell
                      key={entry.label}
                      fill={CLASS_COLORS[idx % CLASS_COLORS.length]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>
    </section>
  );
}
