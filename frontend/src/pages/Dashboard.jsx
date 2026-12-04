import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle } from "lucide-react";

import AnalyticsCharts from "../components/AnalyticsCharts.jsx";
import EventsTable from "../components/EventsTable.jsx";
import FilterBar from "../components/FilterBar.jsx";
import HeaderBar from "../components/HeaderBar.jsx";
import SummaryCards from "../components/SummaryCards.jsx";
import VideoMonitorPanel from "../components/VideoMonitorPanel.jsx";
import {
  buildCsvExportUrl,
  fetchCameras,
  fetchClasses,
  fetchColors,
  fetchDensity,
  fetchDirections,
  fetchEventsPage,
  fetchHealth,
  fetchHourly,
  fetchSummary,
  triggerDemoSimulation,
} from "../services/api.js";

const INITIAL_FILTERS = {
  date: "",
  direction: "ALL",
  vehicle_class: "ALL",
  vehicle_color: "ALL",
};

export default function Dashboard() {
  const [health, setHealth] = useState(null);
  const [cameras, setCameras] = useState(["CAM-01", "CAM-02"]);
  const [selectedCamera, setSelectedCamera] = useState("ALL");
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [page, setPage] = useState(1);

  const [summary, setSummary] = useState(null);
  const [density, setDensity] = useState(null);
  const [directions, setDirections] = useState([]);
  const [colors, setColors] = useState([]);
  const [classes, setClasses] = useState([]);
  const [hourly, setHourly] = useState([]);
  const [eventsPage, setEventsPage] = useState(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [error, setError] = useState("");

  const queryParams = useMemo(
    () => ({
      camera_id: selectedCamera,
      date: filters.date || undefined,
      direction: filters.direction,
      vehicle_class: filters.vehicle_class,
      vehicle_color: filters.vehicle_color,
    }),
    [selectedCamera, filters]
  );

  const loadDashboardData = useCallback(
    async (isManualRefresh = false) => {
      if (isManualRefresh) {
        setRefreshing(true);
      }
      try {
        setError("");
        const [
          healthData,
          cameraMeta,
          summaryData,
          densityData,
          directionData,
          colorData,
          classData,
          hourlyData,
          pageData,
        ] = await Promise.all([
          fetchHealth(),
          fetchCameras(),
          fetchSummary({ camera_id: selectedCamera, date: filters.date || undefined }),
          fetchDensity({ camera_id: selectedCamera }),
          fetchDirections({ camera_id: selectedCamera, date: filters.date || undefined }),
          fetchColors({ camera_id: selectedCamera, date: filters.date || undefined }),
          fetchClasses({ camera_id: selectedCamera, date: filters.date || undefined }),
          fetchHourly({ camera_id: selectedCamera, date: filters.date || undefined }),
          fetchEventsPage(queryParams, page, 12),
        ]);

        setHealth(healthData);
        if (cameraMeta?.cameras?.length) {
          setCameras(cameraMeta.cameras);
        }
        setSummary(summaryData);
        setDensity(densityData);
        setDirections(directionData);
        setColors(colorData);
        setClasses(classData);
        setHourly(hourlyData);
        setEventsPage(pageData);
      } catch (err) {
        setError(
          err?.response?.data?.detail ||
            err?.message ||
            "Unable to reach LanePulse backend API. Verify FastAPI is running on port 8000."
        );
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [selectedCamera, filters.date, queryParams, page]
  );

  useEffect(() => {
    loadDashboardData(false);
  }, [loadDashboardData]);

  // Poll every 8 seconds for near-real-time updates
  useEffect(() => {
    const interval = setInterval(() => {
      loadDashboardData(false);
    }, 8000);
    return () => clearInterval(interval);
  }, [loadDashboardData]);

  const handleFilterChange = (field, value) => {
    setPage(1);
    setFilters((prev) => ({ ...prev, [field]: value }));
  };

  const handleResetFilters = () => {
    setPage(1);
    setFilters(INITIAL_FILTERS);
  };

  const handleSimulateDemo = async () => {
    try {
      setSimulating(true);
      await triggerDemoSimulation(12, selectedCamera);
      await loadDashboardData(true);
    } catch (err) {
      setError(
        err?.response?.data?.detail || "Failed to generate DEMO events."
      );
    } finally {
      setSimulating(false);
    }
  };

  const csvUrl = useMemo(() => buildCsvExportUrl(queryParams), [queryParams]);
  const isDemoMode = (health?.processing_mode || "DEMO") === "DEMO";

  return (
    <div className="app-shell">
      <HeaderBar
        health={health}
        cameras={cameras}
        selectedCamera={selectedCamera}
        onCameraChange={(cam) => {
          setPage(1);
          setSelectedCamera(cam);
        }}
      />

      <main className="dashboard-main">
        {isDemoMode && (
          <div className="demo-banner" role="status">
            <AlertTriangle size={16} />
            <span>
              <strong>DEMO Mode Active:</strong> Events generated or seeded in this mode are explicitly tagged{" "}
              <code>DEMO</code> for testing and demonstration — they are not live NVIDIA DeepStream AI detections.
            </span>
          </div>
        )}

        {error && (
          <div className="error-banner" role="alert">
            <AlertTriangle size={16} />
            <span>{error}</span>
          </div>
        )}

        <SummaryCards summary={summary} density={density} loading={loading} />

        <VideoMonitorPanel
          health={health}
          selectedCamera={selectedCamera}
          onSimulateDemo={handleSimulateDemo}
          simulating={simulating}
        />

        <FilterBar
          filters={filters}
          onFilterChange={handleFilterChange}
          onReset={handleResetFilters}
          onRefresh={() => loadDashboardData(true)}
          csvUrl={csvUrl}
          refreshing={refreshing}
        />

        <AnalyticsCharts
          directions={directions}
          colors={colors}
          classes={classes}
          hourly={hourly}
          loading={loading}
        />

        <EventsTable
          eventsPage={eventsPage}
          loading={loading}
          page={page}
          onPageChange={setPage}
        />
      </main>
    </div>
  );
}
