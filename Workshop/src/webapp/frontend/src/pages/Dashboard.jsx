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

    // keep chart responsive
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
  const roleDetails = getRoleDetails(user?.role);
  const accessLevel = roleDetails.accessLevel;
  const canSeeCharts = accessLevel === "full" || accessLevel === "limited";
  const canSeeRevenueMix = accessLevel === "full";
  const showNotice = accessLevel === "restricted" || accessLevel === "kpi";
  const [mode, setMode] = useState("embedded"); // backend data mode
  const [kpis, setKpis] = useState(null);       // global KPI numbers
  const [freq, setFreq] = useState("W");        // weekly / monthly
  const [ts, setTs] = useState([]);              // sales timeseries
  const [topItems, setTopItems] = useState([]);  // top revenue items
  const [err, setErr] = useState("");

  // Load dashboard data, refetch when aggregation frequency changes
  useEffect(() => {
    (async () => {
      try {
        setErr("");
        const m = await api.mode();
        setMode(m.mode);

        setKpis(await api.globalKpis());
        setTs(await api.salesTimeseries(freq));
        setTopItems(await api.topItems(6));
      } catch (e) {
        setErr(String(e));
      }
    })();
  }, [freq]);

  // Sales over time chart (revenue + units)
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
          { name: "Revenue", type: "line", data: ts.map((d) => d.revenue) },
          { name: "Units", type: "line", yAxisIndex: 1, data: ts.map((d) => d.units) },
        ],
      }),
      [ts]
    ),
    [ts]
  );

  // Revenue mix chart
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
