import React, { useEffect, useMemo, useRef, useState } from "react";
import * as echarts from "echarts";
import { api } from "../api.js";
import { formatCompact } from "../utils/format.js";

// ECharts wrapper hook
function useEChart(option, deps) {
  const ref = useRef(null);

  useEffect(() => {
    if (!ref.current) return;

    const chart = echarts.init(ref.current);
    chart.setOption(option);

    const onResize = () => chart.resize();
    window.addEventListener("resize", onResize);

    return () => {
      window.removeEventListener("resize", onResize);
      chart.dispose();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return ref;
}

export default function Inventory() {
  const [summary, setSummary] = useState(null);
  const [abcData, setAbcData] = useState([]);
  const [doiData, setDoiData] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [leadTimeDays, setLeadTimeDays] = useState(7);
  const [serviceLevel, setServiceLevel] = useState(0.95);
  const [filterStatus, setFilterStatus] = useState("all");
  const [filterAbc, setFilterAbc] = useState("all");
  const [err, setErr] = useState("");

  const debouncedLeadTime = useDebouncedValue(leadTimeDays, 350);
  const debouncedServiceLevel = useDebouncedValue(serviceLevel, 350);

  // Load inventory data
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        setErr("");
        const [summaryRes, abcRes, doiRes] = await Promise.all([
          api.inventorySummary(),
          api.inventoryAbcAnalysis(),
          api.inventoryDaysOfInventory(),
        ]);
        if (!active) return;
        setSummary(summaryRes);
        setAbcData(abcRes);
        setDoiData(doiRes);
      } catch (e) {
        if (!active) return;
        setErr(String(e));
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        setErr("");
        const recs = await api.inventoryRecommendations(debouncedLeadTime, debouncedServiceLevel);
        if (!active) return;
        setRecommendations(recs);
      } catch (e) {
        if (!active) return;
        setErr(String(e));
      }
    })();
    return () => {
      active = false;
    };
  }, [debouncedLeadTime, debouncedServiceLevel]);

  // ABC Analysis chart
  const abcOption = useMemo(() => {
    if (!summary?.abc_breakdown) {
      return {
        title: {
          text: "No ABC data",
          left: "center",
          textStyle: { color: "rgba(255,255,255,0.75)" },
        },
      };
    }

    const breakdown = summary.abc_breakdown;
    const colors = { A: "#ef4444", B: "#f59e0b", C: "#8b5cf6" };

    return {
      tooltip: { trigger: "item" },
      legend: {
        bottom: 0,
        textStyle: { color: "rgba(255,255,255,0.7)" },
      },
      series: [
        {
          name: "ABC Classification",
          type: "pie",
          radius: ["35%", "70%"],
          roseType: "radius",
          data: Object.entries(breakdown).map(([class_, count]) => ({
            value: count,
            name: `Class ${class_}`,
            itemStyle: { color: colors[class_] || "#6b7280" },
          })),
        },
      ],
    };
  }, [summary]);

  const abcRef = useEChart(abcOption, [abcOption]);

  // Status breakdown chart
  const statusOption = useMemo(() => {
    if (!summary?.status_breakdown) {
      return {
        title: {
          text: "No status data",
          left: "center",
          textStyle: { color: "rgba(255,255,255,0.75)" },
        },
      };
    }

    const breakdown = summary.status_breakdown;
    const statusColors = {
      "Out of Stock": "#ef4444",
      "Low Stock": "#f59e0b",
      "Normal": "#22c55e",
      "High Stock": "#3b82f6",
      "Excess Stock": "#8b5cf6",
      "No Demand": "#6b7280",
    };

    return {
      tooltip: { trigger: "item" },
      legend: {
        bottom: 0,
        textStyle: { color: "rgba(255,255,255,0.7)" },
      },
      series: [
        {
          name: "Stock Status",
          type: "pie",
          radius: "60%",
          data: Object.entries(breakdown).map(([status, count]) => ({
            value: count,
            name: status,
            itemStyle: { color: statusColors[status] || "#6b7280" },
          })),
        },
      ],
    };
  }, [summary]);

  const statusRef = useEChart(statusOption, [statusOption]);

  // Filter recommendations
  const filteredRecommendations = useMemo(() => {
    let filtered = recommendations;

    if (filterStatus !== "all") {
      filtered = filtered.filter((r) => r.current_status === filterStatus);
    }

    if (filterAbc !== "all") {
      filtered = filtered.filter((r) => r.abc_class === filterAbc);
    }

    return filtered;
  }, [recommendations, filterStatus, filterAbc]);

  // Urgent items (out of stock or below ROP)
  const urgentItems = useMemo(() => {
    return recommendations.filter(
      (r) => r.current_status === "Out of Stock" || r.current_status === "Below ROP"
    );
  }, [recommendations]);

  return (
    <>
      <div className="headerRow">
        <div>
          <div className="eyebrow">Inventory Optimization</div>
          <h2 className="pageTitle">Inventory Optimization</h2>
          <div className="pillGroup">
            <div className="pill">Safety stock & reorder points</div>
            <div className="pill subtle">ABC analysis & DOI metrics</div>
          </div>
        </div>

        <div className="row">
          <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            <label style={{ fontSize: 12, color: "rgba(255,255,255,0.65)" }}>Lead Time (days)</label>
            <input
              className="input"
              type="number"
              min={1}
              max={90}
              value={leadTimeDays}
              onChange={(e) => setLeadTimeDays(Number(e.target.value))}
              style={{ width: 100 }}
            />
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            <label style={{ fontSize: 12, color: "rgba(255,255,255,0.65)" }}>Service Level</label>
            <select
              className="select"
              value={serviceLevel}
              onChange={(e) => setServiceLevel(Number(e.target.value))}
              style={{ width: 120 }}
            >
              <option value={0.90}>90%</option>
              <option value={0.95}>95%</option>
              <option value={0.99}>99%</option>
            </select>
          </div>
        </div>
      </div>

      {err ? <div className="err">{err}</div> : null}

      {/* Summary KPIs */}
      <div className="grid kpis">
        <div className="card statCard">
          <div className="cardTitle">Total Stock Value</div>
          <div className="cardValue">
            {summary ? formatCompact(summary.total_stock_value) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Total Units</div>
          <div className="cardValue">
            {summary ? formatCompact(summary.total_units, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Low Stock Items</div>
          <div className="cardValue" style={{ color: "#f59e0b" }}>
            {summary ? formatCompact(summary.low_stock_count, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Urgent Actions</div>
          <div className="cardValue" style={{ color: "#ef4444" }}>
            {formatCompact(urgentItems.length, { maximumFractionDigits: 0 })}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Class A Items</div>
          <div className="cardValue">
            {summary?.abc_breakdown?.A || 0}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Total SKUs</div>
          <div className="cardValue">
            {summary ? formatCompact(summary.total_skus, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid insights" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="cardTitle">ABC Classification</div>
          <div className="chartShell" ref={abcRef} />
          <div className="notice" style={{ marginTop: 12 }}>
            A: Top 80% revenue • B: Next 15% • C: Remaining 5%
          </div>
        </div>

        <div className="card">
          <div className="cardTitle">Stock Status Distribution</div>
          <div className="chartShell" ref={statusRef} />
        </div>
      </div>

      {/* Urgent Actions */}
      {urgentItems.length > 0 && (
        <div className="card" style={{ marginTop: 16, border: "2px solid #ef4444" }}>
          <div className="cardTitle" style={{ color: "#ef4444" }}>
            ⚠️ Urgent Actions Required ({urgentItems.length} items)
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>SKU</th>
                <th>Ref</th>
                <th>Brand</th>
                <th>Loc</th>
                <th>Current Stock</th>
                <th>Reorder Point</th>
                <th>Status</th>
                <th>Recommendation</th>
              </tr>
            </thead>
            <tbody>
              {urgentItems.slice(0, 20).map((r, idx) => (
                <tr key={idx}>
                  <td>{r.SKU}</td>
                  <td>{r.Ref || "—"}</td>
                  <td>{r.Brand || "—"}</td>
                  <td>{r.Loc || "—"}</td>
                  <td>{formatCompact(r.StockOnHand, { maximumFractionDigits: 0 })}</td>
                  <td>{formatCompact(r.reorder_point, { maximumFractionDigits: 0 })}</td>
                  <td style={{ color: "#ef4444" }}>{r.current_status}</td>
                  <td style={{ color: "#ef4444", fontWeight: 600 }}>{r.recommendation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Recommendations Table */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Inventory Recommendations</div>
        <div className="row" style={{ marginBottom: 12, gap: 12 }}>
          <select className="select" value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
            <option value="all">All Statuses</option>
            <option value="Out of Stock">Out of Stock</option>
            <option value="Below ROP">Below ROP</option>
            <option value="At ROP">At ROP</option>
            <option value="Above ROP">Above ROP</option>
          </select>
          <select className="select" value={filterAbc} onChange={(e) => setFilterAbc(e.target.value)}>
            <option value="all">All Classes</option>
            <option value="A">Class A</option>
            <option value="B">Class B</option>
            <option value="C">Class C</option>
          </select>
        </div>
        <table className="table">
          <thead>
            <tr>
              <th>SKU</th>
              <th>Ref</th>
              <th>Brand</th>
              <th>Loc</th>
              <th>Current Stock</th>
              <th>Avg Daily Demand</th>
              <th>Safety Stock</th>
              <th>Reorder Point</th>
              <th>Status</th>
              <th>ABC</th>
              <th>Recommendation</th>
            </tr>
          </thead>
          <tbody>
            {filteredRecommendations.slice(0, 100).map((r, idx) => (
              <tr key={idx}>
                <td>{r.SKU}</td>
                <td>{r.Ref || "—"}</td>
                <td>{r.Brand || "—"}</td>
                <td>{r.Loc || "—"}</td>
                <td>{formatCompact(r.StockOnHand, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.avg_daily_demand, { maximumFractionDigits: 1 })}</td>
                <td>{formatCompact(r.safety_stock, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.reorder_point, { maximumFractionDigits: 0 })}</td>
                <td>{r.current_status}</td>
                <td>
                  <span
                    style={{
                      padding: "2px 8px",
                      borderRadius: 4,
                      backgroundColor:
                        r.abc_class === "A" ? "#ef4444" : r.abc_class === "B" ? "#f59e0b" : "#8b5cf6",
                      color: "white",
                      fontSize: 11,
                    }}
                  >
                    {r.abc_class}
                  </span>
                </td>
                <td>{r.recommendation}</td>
              </tr>
            ))}
            {filteredRecommendations.length === 0 && (
              <tr>
                <td colSpan={11} style={{ color: "rgba(255,255,255,0.65)" }}>
                  No recommendations match the selected filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Days of Inventory Table */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Days of Inventory (DOI)</div>
        <table className="table">
          <thead>
            <tr>
              <th>SKU</th>
              <th>Ref</th>
              <th>Brand</th>
              <th>Loc</th>
              <th>Stock On Hand</th>
              <th>Avg Daily Demand</th>
              <th>Days of Inventory</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {doiData.slice(0, 50).map((r, idx) => (
              <tr key={idx}>
                <td>{r.SKU}</td>
                <td>{r.Ref || "—"}</td>
                <td>{r.Brand || "—"}</td>
                <td>{r.Loc || "—"}</td>
                <td>{formatCompact(r.StockOnHand, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.avg_daily_demand, { maximumFractionDigits: 1 })}</td>
                <td>
                  {r.days_of_inventory === 999
                    ? "∞"
                    : formatCompact(r.days_of_inventory, { maximumFractionDigits: 1 })}
                </td>
                <td>{r.status}</td>
              </tr>
            ))}
            {doiData.length === 0 && (
              <tr>
                <td colSpan={8} style={{ color: "rgba(255,255,255,0.65)" }}>
                  No DOI data available.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}

function useDebouncedValue(value, delayMs) {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);

  return debounced;
}
