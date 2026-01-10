// Dashboard page: shows global KPIs, sales trends, and a quick revenue mix view

import React, { useEffect, useMemo, useRef, useState } from "react";
import * as echarts from "echarts";
import { api } from "../api.js";
import { formatCompact } from "../utils/format.js";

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
  const option = useMemo(() => {
    return {
      tooltip: { trigger: "axis" },
      legend: { textStyle: { color: "rgba(255,255,255,0.75)" } },
      xAxis: {
        type: "category",
        data: ts.map((r) => r.period),
        axisLabel: { color: "rgba(255,255,255,0.65)" },
      },
      yAxis: [
        { type: "value", axisLabel: { color: "rgba(255,255,255,0.65)" } },
        { type: "value", axisLabel: { color: "rgba(255,255,255,0.65)" } },
      ],
      series: [
        {
          name: "Revenue",
          type: "line",
          smooth: true,
          data: ts.map((r) => r.total_revenue),
          yAxisIndex: 0,
        },
        {
          name: "Units",
          type: "bar",
          data: ts.map((r) => r.total_units),
          yAxisIndex: 1,
        },
      ],
      grid: { left: 40, right: 30, top: 40, bottom: 40 },
    };
  }, [ts]);

  const chartRef = useEChart(option, [option]);

  // Revenue mix for top items
  const mixOption = useMemo(() => {
    if (!topItems.length) {
      return {
        title: {
          text: "No items to display yet",
          left: "center",
          textStyle: { color: "rgba(255,255,255,0.75)" },
        },
      };
    }

    return {
      tooltip: { trigger: "item" },
      legend: {
        bottom: 0,
        textStyle: { color: "rgba(255,255,255,0.7)" },
      },
      series: [
        {
          name: "Top Revenue Mix",
          type: "pie",
          radius: ["35%", "70%"],
          roseType: "radius",
          data: topItems.map((item) => ({
            value: Number(item.total_revenue ?? 0),
            name: item.Ref,
          })),
        },
      ],
    };
  }, [topItems]);

  const mixRef = useEChart(mixOption, [mixOption]);

  return (
    <>
      <div className="headerRow">
        <div>
          <div className="eyebrow">Supply Chain Control Tower</div>
          <h2 className="pageTitle">Dashboard</h2>
          <div className="pillGroup">
            <div className="pill">
              Data mode: <b>{mode}</b>
            </div>
            <div className="pill subtle">Live KPIs & demand pulse</div>
          </div>
        </div>

        <select className="select" value={freq} onChange={(e) => setFreq(e.target.value)}>
          <option value="W">Weekly</option>
          <option value="M">Monthly</option>
        </select>
      </div>

      {err ? <div className="err">{err}</div> : null}

      <div className="grid kpis">
        <div className="card statCard">
          <div className="cardTitle">Total Revenue</div>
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

      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Sales Over Time</div>
        <div style={{ height: 360 }} ref={chartRef} />
      </div>

      <div className="grid insights" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="cardTitle">Revenue Mix (Top Items)</div>
          <div className="chartShell" ref={mixRef} />
        </div>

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
