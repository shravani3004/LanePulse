import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

function cleanParams(params = {}) {
  const cleaned = {};
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "" && value !== "ALL") {
      cleaned[key] = value;
    }
  });
  return cleaned;
}

export async function fetchHealth() {
  const { data } = await apiClient.get("/api/health");
  return data;
}

export async function fetchCameras() {
  const { data } = await apiClient.get("/api/analytics/cameras");
  return data;
}

export async function fetchSummary(filters = {}) {
  const { data } = await apiClient.get("/api/analytics/summary", {
    params: cleanParams(filters),
  });
  return data;
}

export async function fetchDirections(filters = {}) {
  const { data } = await apiClient.get("/api/analytics/directions", {
    params: cleanParams(filters),
  });
  return data;
}

export async function fetchColors(filters = {}) {
  const { data } = await apiClient.get("/api/analytics/colors", {
    params: cleanParams(filters),
  });
  return data;
}

export async function fetchClasses(filters = {}) {
  const { data } = await apiClient.get("/api/analytics/classes", {
    params: cleanParams(filters),
  });
  return data;
}

export async function fetchLanes(filters = {}) {
  const { data } = await apiClient.get("/api/analytics/lanes", {
    params: cleanParams(filters),
  });
  return data;
}

export async function fetchHourly(filters = {}) {
  const { data } = await apiClient.get("/api/analytics/hourly", {
    params: cleanParams(filters),
  });
  return data;
}

export async function fetchDensity(filters = {}) {
  const { data } = await apiClient.get("/api/analytics/density", {
    params: cleanParams(filters),
  });
  return data;
}

export async function fetchRecentEvents(filters = {}, limit = 20) {
  const { data } = await apiClient.get("/api/events/recent", {
    params: cleanParams({ ...filters, limit }),
  });
  return data;
}

export async function fetchEventsPage(filters = {}, page = 1, pageSize = 15) {
  const { data } = await apiClient.get("/api/events", {
    params: cleanParams({ ...filters, page, page_size: pageSize }),
  });
  return data;
}

export async function triggerDemoSimulation(count = 12, cameraId = "CAM-01") {
  const { data } = await apiClient.post("/api/demo/simulate", null, {
    params: { count, camera_id: cameraId === "ALL" ? "CAM-01" : cameraId },
  });
  return data;
}

export function buildCsvExportUrl(filters = {}) {
  const params = new URLSearchParams(cleanParams(filters));
  const queryString = params.toString();
  return `${API_BASE_URL}/api/export/csv${queryString ? `?${queryString}` : ""}`;
}
