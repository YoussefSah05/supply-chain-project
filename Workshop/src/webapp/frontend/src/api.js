// Central place for all frontend → backend calls
const API_BASE = "http://127.0.0.1:8000/api";

// GET helper: throws backend text as error when status != 2xx
async function apiGet(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

// POST helper for multipart/form-data uploads (no JSON header on purpose)
async function apiPost(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    body,
  });
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

// POST helper for JSON payloads
async function apiPostJson(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await res.text());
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
  uploadTableFile: (name, formData) => apiPost(`/data/table/upload?name=${encodeURIComponent(name)}`, formData),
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
