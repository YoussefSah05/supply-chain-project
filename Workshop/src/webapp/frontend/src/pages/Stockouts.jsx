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

export default function Stockouts() {
  const [kpis, setKpis] = useState(null);
  const [freq, setFreq] = useState("W");
  const [timeseries, setTimeseries] = useState([]);
  const [topSkus, setTopSkus] = useState([]);
  const [revenueImpact, setRevenueImpact] = useState([]);
  const [topN, setTopN] = useState(10);
  const [err, setErr] = useState("");

  // Load all stockout data
  useEffect(() => {
    (async () => {
      try {
        setErr("");
        setKpis(await api.stockoutKpis());
        setTimeseries(await api.stockoutTimeseries(freq));
        setTopSkus(await api.topStockoutSkus(topN));
        setRevenueImpact(await api.stockoutRevenueImpact());
      } catch (e) {
        setErr(String(e));
      }
    })();
  }, [freq, topN]);

  // Time series chart
  const timeseriesOption = useMemo(() => {
    return {
      tooltip: { trigger: "axis" },
      legend: { textStyle: { color: "rgba(255,255,255,0.75)" } },
      xAxis: {
        type: "category",
        data: timeseries.map((r) => r.period),
        axisLabel: { color: "rgba(255,255,255,0.65)" },
      },
      yAxis: [
        {
          type: "value",
          name: "Stockout Days",
          axisLabel: { color: "rgba(255,255,255,0.65)" },
        },
        {
          type: "value",
          name: "Rate %",
          axisLabel: { color: "rgba(255,255,255,0.65)", formatter: "{value}%" },
        },
      ],
      series: [
        {
          name: "Stockout Days",
          type: "bar",
          data: timeseries.map((r) => r.stockout_days),
          yAxisIndex: 0,
          itemStyle: { color: "#ef4444" },
        },
        {
          name: "Unique SKUs",
          type: "line",
          data: timeseries.map((r) => r.unique_skus),
          yAxisIndex: 0,
          lineStyle: { color: "#f59e0b" },
        },
        {
          name: "Stockout Rate",
          type: "line",
          data: timeseries.map((r) => r.stockout_rate),
          yAxisIndex: 1,
          lineStyle: { color: "#8b5cf6", type: "dashed" },
        },
      ],
      grid: { left: 40, right: 40, top: 40, bottom: 40 },
    };
  }, [timeseries]);

  const timeseriesRef = useEChart(timeseriesOption, [timeseriesOption]);

  // Revenue impact chart
  const revenueImpactOption = useMemo(() => {
    if (!revenueImpact.length) {
      return {
        title: {
          text: "No revenue impact data",
          left: "center",
          textStyle: { color: "rgba(255,255,255,0.75)" },
        },
      };
    }

    // Top 15 by lost revenue
    const top15 = revenueImpact.slice(0, 15);

    return {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
      },
      xAxis: {
        type: "value",
        axisLabel: { color: "rgba(255,255,255,0.65)" },
      },
      yAxis: {
        type: "category",
        data: top15.map((r) => r.SKU || r.Ref || "Unknown"),
        axisLabel: { color: "rgba(255,255,255,0.65)" },
      },
      series: [
        {
          name: "Estimated Lost Revenue",
          type: "bar",
          data: top15.map((r) => r.estimated_lost_revenue || 0),
          itemStyle: { color: "#ef4444" },
        },
      ],
      grid: { left: 200, right: 40, top: 40, bottom: 40 },
    };
  }, [revenueImpact]);

  const revenueImpactRef = useEChart(revenueImpactOption, [revenueImpactOption]);

  const totalLostRevenue = useMemo(() => {
    return revenueImpact.reduce((sum, r) => sum + (r.estimated_lost_revenue || 0), 0);
  }, [revenueImpact]);

  return (
    <>
      <div className="headerRow">
        <div>
          <div className="eyebrow">Stockout Analysis</div>
          <h2 className="pageTitle">Stockout Analysis & Impact</h2>
          <div className="pillGroup">
            <div className="pill">Lost revenue analysis</div>
            <div className="pill subtle">Risk identification</div>
          </div>
        </div>

        <select className="select" value={freq} onChange={(e) => setFreq(e.target.value)}>
          <option value="W">Weekly</option>
          <option value="M">Monthly</option>
        </select>
      </div>

      {err ? <div className="err">{err}</div> : null}

      {/* KPIs */}
      <div className="grid kpis">
        <div className="card statCard">
          <div className="cardTitle">Total Stockout Days</div>
          <div className="cardValue">
            {kpis ? formatCompact(kpis.total_stockout_days, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">SKUs Affected</div>
          <div className="cardValue">
            {kpis ? formatCompact(kpis.unique_skus_with_stockouts, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Avg Duration</div>
          <div className="cardValue">
            {kpis ? `${kpis.avg_stockout_duration?.toFixed(1) || 0} days` : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Max Duration</div>
          <div className="cardValue">
            {kpis ? `${kpis.max_stockout_duration || 0} days` : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Stockout Events</div>
          <div className="cardValue">
            {kpis ? formatCompact(kpis.stockout_frequency, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Est. Lost Revenue</div>
          <div className="cardValue" style={{ color: "#ef4444" }}>
            {formatCompact(totalLostRevenue)}
          </div>
        </div>
      </div>

      {/* Time series chart */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Stockout Trends Over Time</div>
        <div style={{ height: 360 }} ref={timeseriesRef} />
      </div>

      {/* Top SKUs and Revenue Impact */}
      <div className="grid insights" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="cardTitle">Top Stockout SKUs</div>
          <div className="row" style={{ marginBottom: 12 }}>
            <input
              className="input"
              type="number"
              min={5}
              max={50}
              value={topN}
              onChange={(e) => setTopN(Number(e.target.value))}
              style={{ width: 80 }}
            />
            <span style={{ marginLeft: 8, color: "rgba(255,255,255,0.65)" }}>items</span>
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>SKU</th>
                <th>Ref</th>
                <th>Brand</th>
                <th>Loc</th>
                <th>Days</th>
                <th>Periods</th>
                <th>Avg Dur</th>
                <th>Max Dur</th>
              </tr>
            </thead>
            <tbody>
              {topSkus.map((r, idx) => (
                <tr key={idx}>
                  <td>{r.SKU}</td>
                  <td>{r.Ref || "—"}</td>
                  <td>{r.Brand || "—"}</td>
                  <td>{r.Loc || "—"}</td>
                  <td>{formatCompact(r.stockout_days, { maximumFractionDigits: 0 })}</td>
                  <td>{r.stockout_periods || 0}</td>
                  <td>{r.avg_duration?.toFixed(1) || "—"} days</td>
                  <td>{r.max_duration || 0} days</td>
                </tr>
              ))}
              {topSkus.length === 0 && (
                <tr>
                  <td colSpan={8} style={{ color: "rgba(255,255,255,0.65)" }}>
                    No stockout data available.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="card">
          <div className="cardTitle">Revenue Impact Analysis</div>
          <div style={{ height: 400 }} ref={revenueImpactRef} />
          <div className="notice" style={{ marginTop: 12 }}>
            Estimated lost revenue based on average daily sales during non-stockout periods.
          </div>
        </div>
      </div>

      {/* Detailed Revenue Impact Table */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Revenue Impact Details (Top 20)</div>
        <table className="table">
          <thead>
            <tr>
              <th>SKU</th>
              <th>Ref</th>
              <th>Brand</th>
              <th>Loc</th>
              <th>Stockout Days</th>
              <th>Avg Daily Revenue</th>
              <th>Est. Lost Revenue</th>
            </tr>
          </thead>
          <tbody>
            {revenueImpact.slice(0, 20).map((r, idx) => (
              <tr key={idx}>
                <td>{r.SKU}</td>
                <td>{r.Ref || "—"}</td>
                <td>{r.Brand || "—"}</td>
                <td>{r.Loc || "—"}</td>
                <td>{formatCompact(r.stockout_days, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.avg_daily_revenue || 0)}</td>
                <td style={{ color: "#ef4444", fontWeight: 600 }}>
                  {formatCompact(r.estimated_lost_revenue || 0)}
                </td>
              </tr>
            ))}
            {revenueImpact.length === 0 && (
              <tr>
                <td colSpan={7} style={{ color: "rgba(255,255,255,0.65)" }}>
                  No revenue impact data available.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
