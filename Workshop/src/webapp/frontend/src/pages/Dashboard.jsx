import React, { useEffect, useMemo, useRef, useState } from "react";
import * as echarts from "echarts";
import { api } from "../api.js";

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
  const [mode, setMode] = useState("embedded");
  const [kpis, setKpis] = useState(null);
  const [freq, setFreq] = useState("W");
  const [ts, setTs] = useState([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    (async () => {
      try {
        setErr("");
        const m = await api.mode();
        setMode(m.mode);
        const k = await api.globalKpis();
        setKpis(k);
        const t = await api.salesTimeseries(freq);
        setTs(t);
      } catch (e) {
        setErr(String(e));
      }
    })();
  }, [freq]);

  const option = useMemo(() => {
    const periods = ts.map((r) => r.period);
    const revenue = ts.map((r) => r.total_revenue);
    const units = ts.map((r) => r.total_units);
    return {
      tooltip: { trigger: "axis" },
      legend: { textStyle: { color: "rgba(255,255,255,0.75)" } },
      xAxis: { type: "category", data: periods, axisLabel: { color: "rgba(255,255,255,0.65)" } },
      yAxis: [
        { type: "value", axisLabel: { color: "rgba(255,255,255,0.65)" } },
        { type: "value", axisLabel: { color: "rgba(255,255,255,0.65)" } },
      ],
      series: [
        { name: "Revenue", type: "line", smooth: true, data: revenue, yAxisIndex: 0 },
        { name: "Units", type: "bar", data: units, yAxisIndex: 1 },
      ],
      grid: { left: 40, right: 30, top: 40, bottom: 40 },
    };
  }, [ts]);

  const chartRef = useEChart(option, [option]);

  return (
    <>
      <div className="headerRow">
        <div>
          <h2 style={{ margin: 0 }}>Dashboard</h2>
          <div className="pill">Data mode: <b>{mode}</b></div>
        </div>

        <div className="row">
          <select className="select" value={freq} onChange={(e) => setFreq(e.target.value)}>
            <option value="W">Weekly</option>
            <option value="M">Monthly</option>
          </select>
        </div>
      </div>

      {err ? <div className="err">{err}</div> : null}

      <div className="grid kpis">
        <div className="card">
          <div className="cardTitle">Total Revenue</div>
          <div className="cardValue">{kpis ? kpis.total_revenue.toFixed(2) : "—"}</div>
        </div>
        <div className="card">
          <div className="cardTitle">Units Sold</div>
          <div className="cardValue">{kpis ? kpis.total_units_sold.toFixed(0) : "—"}</div>
        </div>
        <div className="card">
          <div className="cardTitle">Orders</div>
          <div className="cardValue">{kpis ? kpis.nb_orders : "—"}</div>
        </div>
        <div className="card">
          <div className="cardTitle">SKUs / Items</div>
          <div className="cardValue">
            {kpis ? `${kpis.nb_skus} / ${kpis.nb_items}` : "—"}
          </div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 14 }}>
        <div className="cardTitle">Sales Over Time</div>
        <div style={{ height: 360 }} ref={chartRef} />
      </div>
    </>
  );
}
