const API_BASE = "http://127.0.0.1:8000/api";

async function apiGet(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

async function apiPost(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    body,
  });
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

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

  // Forecast
  forecastSku: (sku, { horizon, freq, nSamples, useSeasonal, seed }) =>
    apiGet(
      `/forecast/sku?sku=${encodeURIComponent(sku)}&horizon=${horizon}&freq=${encodeURIComponent(
        freq
      )}&n_samples=${nSamples}&use_seasonal=${useSeasonal}&seed=${seed}`
    ),

  // Keep your other endpoints if you use them
  globalKpis: () => apiGet("/kpis/global"),
  salesTimeseries: (freq) => apiGet(`/kpis/sales-timeseries?freq=${encodeURIComponent(freq)}`),
  topItems: (n) => apiGet(`/items/top-by-revenue?n=${encodeURIComponent(n)}`),

  // data upload/reset if you already have
  resetData: () => apiPost("/data/reset"),
  uploadAll: (formData) => apiPost("/data/upload", formData),
  mode: () => apiGet("/data/mode"),
  getDateRange: () => apiGet("/kpis/date-range"),
  getTable: (name, limit = 500) => apiGet(`/data/table?name=${encodeURIComponent(name)}&limit=${limit}`),
  saveTable: (name, rows) => apiPostJson(`/data/table`, { name, rows }),
  flows: (start, end, topN) =>
    apiGet(`/flows/lanes?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}&top_n=${topN}`),
};
