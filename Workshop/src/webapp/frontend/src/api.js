// Central place for all frontend → backend calls
const API_BASE = "http://127.0.0.1:8000/api";

// MUST match AuthContext STORAGE_KEYS.currentUser
const CURRENT_USER_KEY = "sc_current_user";

function getCurrentUserFromStorage() {
  try {
    const raw = sessionStorage.getItem(CURRENT_USER_KEY);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function buildHeaders(extra = {}) {
  const user = getCurrentUserFromStorage();

  // Optional identity headers: useful for debugging and for lightweight RBAC
  // If your backend ignores them, it won't break anything.
  const identityHeaders = user
    ? {
        "X-User-Id": user.id ?? "",
        "X-User-Email": user.email ?? "",
        "X-User-Role": user.role ?? "",
      }
    : {};

  return { ...identityHeaders, ...extra };
}

async function readError(res) {
  const contentType = res.headers.get("content-type") || "";
  try {
    if (contentType.includes("application/json")) {
      const data = await res.json();
      return data?.error || data?.message || JSON.stringify(data);
    }
    return await res.text();
  } catch {
    return `HTTP ${res.status}`;
  }
}

// GET helper
async function apiGet(path) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "GET",
    credentials: "include",
    headers: buildHeaders(),
  });

  if (!res.ok) throw new Error(await readError(res));
  return await res.json();
}

// POST helper for multipart/form-data uploads
async function apiPost(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    credentials: "include",
    headers: buildHeaders(),
    body,
  });

  if (!res.ok) throw new Error(await readError(res));
  return await res.json();
}

// POST helper for JSON payloads
async function apiPostJson(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    credentials: "include",
    headers: buildHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(body),
  });

  if (!res.ok) throw new Error(await readError(res));
  return await res.json();
}

export const api = {
  // Meta
  listSkus: () => apiGet("/meta/skus"),

  // Forecast (older signature kept for compatibility with existing calls)
  forecastSku: (sku, { horizon, freq, nSamples, useSeasonal, seed }) =>
    apiGet(
      `/forecast/sku?sku=${encodeURIComponent(sku)}&horizon=${horizon}&freq=${encodeURIComponent(
        freq
      )}&n_samples=${nSamples}&use_seasonal=${useSeasonal}&seed=${seed}`
    ),

  // Forecast (more flexible: accepts either snake_case or camelCase args)
  forecast: ({ sku, horizon, freq, n_samples, nSamples, use_seasonal, useSeasonal, seed }) =>
    apiGet(
      `/forecast/sku?sku=${encodeURIComponent(sku)}&horizon=${horizon}&freq=${encodeURIComponent(
        freq
      )}&n_samples=${nSamples ?? n_samples}&use_seasonal=${useSeasonal ?? use_seasonal}&seed=${seed}`
    ),

  // Dashboard / KPIs
  globalKpis: () => apiGet("/kpis/global"),
  salesTimeseries: (freq) => apiGet(`/kpis/sales-timeseries?freq=${encodeURIComponent(freq)}`),
  topItems: (n) => apiGet(`/items/top-by-revenue?n=${encodeURIComponent(n)}`),

  // Data manager endpoints
  resetData: () => apiPost("/data/reset"),
  uploadAll: (formData) => apiPost("/data/upload", formData),
  uploadTableFile: (name, formData) =>
    apiPost(`/data/table/upload?name=${encodeURIComponent(name)}`, formData),
  getTableSchema: (name) => apiGet(`/data/table/schema/${encodeURIComponent(name)}`),
  mode: () => apiGet("/data/mode"),
  getDateRange: () => apiGet("/kpis/date-range"),
  getTable: (name, limit = 500) => apiGet(`/data/table?name=${encodeURIComponent(name)}&limit=${limit}`),
  saveTable: (name, rows) => apiPostJson(`/data/table`, { name, rows }),

  // Flows map
  flows: (start, end, topN) =>
    apiGet(`/flows/lanes?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}&top_n=${topN}`),

  // Stockouts
  stockoutKpis: () => apiGet("/stockouts/kpis"),
  stockoutTimeseries: (freq) => apiGet(`/stockouts/timeseries?freq=${encodeURIComponent(freq)}`),
  topStockoutSkus: (n) => apiGet(`/stockouts/top-skus?n=${encodeURIComponent(n)}`),
  stockoutRevenueImpact: () => apiGet("/stockouts/revenue-impact"),

  // Inventory Optimization
  inventoryAbcAnalysis: () => apiGet("/inventory/abc-analysis"),
  inventoryDaysOfInventory: () => apiGet("/inventory/days-of-inventory"),
  inventoryRecommendations: (leadTimeDays, serviceLevel) =>
    apiGet(`/inventory/recommendations?lead_time_days=${leadTimeDays}&service_level=${serviceLevel}`),
  inventorySummary: () => apiGet("/inventory/summary"),

  // Supplier Performance
  supplierPerformance: () => apiGet("/suppliers/performance"),
  supplierLeadTimes: () => apiGet("/suppliers/lead-times"),
  supplierRanking: () => apiGet("/suppliers/ranking"),
  supplierRisk: () => apiGet("/suppliers/risk"),
  supplierSummary: () => apiGet("/suppliers/summary"),
};
