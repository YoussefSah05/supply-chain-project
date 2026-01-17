// Dashboard page: shows global KPIs, sales trends, and a quick revenue mix view

import React, { useEffect, useMemo, useRef, useState } from "react";
import * as echarts from "echarts";
import { useAuth } from "../AuthContext.jsx";
import { api } from "../api.js";
import { formatCompact } from "../utils/format.js";
import { getRoleDetails } from "../utils/roles.js";

// Small helper hook to bind an ECharts instance to a ref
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

export default function Dashboard() {
  const { user } = useAuth();

  // Safe fallback (prevents blank screen on missing mapping)
  const roleDetails = getRoleDetails(user?.role) ?? getRoleDetails("visitor");
  const accessLevel = roleDetails?.accessLevel ?? "kpi";

  const canSeeCharts = accessLevel === "full" || accessLevel === "limited";
  const canSeeRevenueMix = accessLevel === "full";
  const showNotice = accessLevel === "restricted" || accessLevel === "kpi";

  const [mode, setMode] = useState("embedded");
  const [kpis, setKpis] = useState(null);
  const [freq, setFreq] = useState("W");
  const [chartType, setChartType] = useState("line");
  const [ts, setTs] = useState([]);
  const [topItems, setTopItems] = useState([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    let active = true;

    (async () => {
      setErr("");

      const baseResults = await Promise.allSettled([api.mode(), api.globalKpis()]);
      const [modeResult, kpisResult] = baseResults;

      if (!active) return;

      if (modeResult.status === "fulfilled") {
        setMode(modeResult.value.mode);
      } else {
        console.warn("Dashboard mode load failed:", modeResult.reason);
      }

      if (kpisResult.status === "fulfilled") {
        setKpis(kpisResult.value);
      } else {
        console.error("Dashboard KPI load failed:", kpisResult.reason);
        setErr(kpisResult.reason?.message ? kpisResult.reason.message : String(kpisResult.reason));
        return;
      }

      if (canSeeCharts) {
        try {
          const t = await api.salesTimeseries(freq);
          if (!active) return;
          const normalized = Array.isArray(t)
            ? t
                .map((row) => ({
                  t: row?.t ?? row?.period ?? row?.date ?? row?.time ?? null,
                  revenue: row?.revenue ?? row?.total_revenue ?? row?.totalRevenue ?? 0,
                  units: row?.units ?? row?.total_units ?? row?.totalUnits ?? 0,
                }))
                .filter((row) => row.t)
            : [];
          setTs(normalized);
        } catch (e) {
          console.warn("Dashboard timeseries load failed:", e);
          if (!active) return;
          setTs([]);
        }
      } else {
        setTs([]);
      }

      if (canSeeRevenueMix) {
        try {
          const top = await api.topItems(6);
          if (!active) return;
          const normalized = Array.isArray(top)
            ? top.map((row) => ({
                sku: row?.sku ?? row?.Ref ?? row?.ref ?? row?.SKU ?? "Unknown",
                revenue: row?.revenue ?? row?.total_revenue ?? row?.totalRevenue ?? 0,
              }))
            : [];
          setTopItems(normalized);
        } catch (e) {
          console.warn("Dashboard top items load failed:", e);
          if (!active) return;
          setTopItems([]);
        }
      } else {
        setTopItems([]);
      }
    })();

    return () => {
      active = false;
    };
  }, [freq, canSeeCharts, canSeeRevenueMix]);

  const chartRef = useEChart(
    useMemo(
      () => ({
        tooltip: { trigger: "axis" },
        legend: { data: ["Revenue", "Units"] },
        xAxis: { type: "category", data: ts.map((d) => d.t) },
        yAxis: [
          { type: "value", name: "Revenue" },
          { type: "value", name: "Units" },
        ],
        series: [
          { name: "Revenue", type: chartType, data: ts.map((d) => d.revenue) },
          { name: "Units", type: chartType, yAxisIndex: 1, data: ts.map((d) => d.units) },
        ],
      }),
      [ts, chartType]
    ),
    [ts, chartType]
  );

  const mixRef = useEChart(
    useMemo(
      () => ({
        tooltip: { trigger: "item" },
        series: [
          {
            type: "pie",
            radius: ["40%", "70%"],
            data: topItems.map((it) => ({ name: it.sku, value: it.revenue })),
          },
        ],
      }),
      [topItems]
    ),
    [topItems]
  );

  return (
    <>
      {err ? (
        <div className="card" style={{ marginBottom: 16 }}>
          <div className="cardTitle">Dashboard error</div>
          <div className="notice">{err}</div>
        </div>
      ) : null}

      <div className="grid stats">
        <div className="card statCard">
          <div className="cardTitle">Revenue</div>
          <div className="cardValue">{kpis ? formatCompact(kpis.total_revenue) : "—"}</div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Units Sold</div>
          <div className="cardValue">
            {kpis ? formatCompact(kpis.total_units_sold, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Orders</div>
          <div className="cardValue">
            {kpis ? formatCompact(kpis.nb_orders, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">SKUs / Items</div>
          <div className="cardValue">
            {kpis
              ? `${formatCompact(kpis.nb_skus, { maximumFractionDigits: 0 })} / ${formatCompact(
                  kpis.nb_items,
                  { maximumFractionDigits: 0 }
                )}`
              : "—"}
          </div>
        </div>
      </div>

      {showNotice ? (
        <div className="card noticeCard" style={{ marginTop: 16 }}>
          <div className="cardTitle">Limited visibility</div>
          <div className="notice">
            Your profile is set to <b>{roleDetails.label}</b>. Detailed trends and mix analytics are hidden to
            protect sensitive data.
          </div>
        </div>
      ) : null}

      {canSeeCharts ? (
        <div className="card" style={{ marginTop: 16 }}>
          <div className="cardTitle">Sales Over Time</div>
          <div className="row" style={{ marginBottom: 12 }}>
            <div className="formRow" style={{ minWidth: 180 }}>
              <label className="formLabel" htmlFor="trend-frequency">
                Trend Frequency
              </label>
              <select
                id="trend-frequency"
                className="select"
                value={freq}
                onChange={(event) => setFreq(event.target.value)}
              >
                <option value="W">Weekly</option>
                <option value="M">Monthly</option>
              </select>
            </div>
            <div className="formRow" style={{ minWidth: 180 }}>
              <label className="formLabel" htmlFor="trend-chart">
                Chart Style
              </label>
              <select
                id="trend-chart"
                className="select"
                value={chartType}
                onChange={(event) => setChartType(event.target.value)}
              >
                <option value="line">Line</option>
                <option value="bar">Bar</option>
              </select>
            </div>
          </div>
          <div style={{ height: 360 }} ref={chartRef} />
        </div>
      ) : null}

      <div className="grid insights" style={{ marginTop: 16 }}>
        {canSeeRevenueMix ? (
          <div className="card">
            <div className="cardTitle">Revenue Mix (Top Items)</div>
            <div className="chartShell" ref={mixRef} />
          </div>
        ) : (
          <div className="card mutedCard">
            <div className="cardTitle">Revenue Mix (Top Items)</div>
            <div className="notice">Revenue mix details are available to managers and admins only.</div>
          </div>
        )}

        <div className="card">
          <div className="cardTitle">Operational Notes</div>
          <div className="notice">
            Review seasonal spikes before committing safety stock. Use forecast bands to plan buffer inventory.
          </div>
        </div>
      </div>
    </>
  );
}
