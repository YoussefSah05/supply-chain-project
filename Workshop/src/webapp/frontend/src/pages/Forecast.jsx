import React, { useContext, useMemo, useRef, useEffect, useState } from "react";
import * as echarts from "echarts";
import { api } from "../api.js";
import SkuNavBar from "../components/SkuNavBar.jsx";
import { SkuContext } from "../main.jsx";

function Chart({ option }) {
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
  }, [option]);
  return <div ref={ref} style={{ height: 460, width: "100%" }} />;
}

function bandSeries(low, high, name, opacity) {
  // stack trick: low line (invisible) + (high-low) area
  const diff = high.map((h, i) => (h == null || low[i] == null ? null : h - low[i]));
  return [
    { name: `${name}-low`, type: "line", data: low, stack: name, symbol: "none", lineStyle: { opacity: 0 } },
    { name, type: "line", data: diff, stack: name, symbol: "none", lineStyle: { opacity: 0 }, areaStyle: { opacity } },
  ];
}

export default function Forecast() {
  const { sku, setSku } = useContext(SkuContext);

  const [freq, setFreq] = useState("W");
  const [horizon, setHorizon] = useState(8);
  const [nSamples, setNSamples] = useState(1000);
  const [seed, setSeed] = useState(0);
  const [useSeasonal, setUseSeasonal] = useState(true);
  const [showTrajectories, setShowTrajectories] = useState(true);

  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const [running, setRunning] = useState(false);

  async function run() {
    try {
      setErr("");
      if (!sku) {
        setErr("Please select a SKU.");
        return;
      }
      setRunning(true);
      const r = await api.forecastSku(sku, {
        horizon,
        freq,
        nSamples,
        useSeasonal,
        seed,
      });
      setRows(r);
    } catch (e) {
      setErr(String(e));
      setRows([]);
    } finally {
      setRunning(false);
    }
  }

  const option = useMemo(() => {
    if (!rows.length) {
      return {
        title: { text: "Run a forecast to see results", left: "center", textStyle: { color: "rgba(255,255,255,0.75)" } },
      };
    }

    const x = rows.map((r) => r.period);
    const mean = rows.map((r) => Number(r.mean ?? 0));

    const p10 = rows.map((r) => (r.kind === "forecast" ? Number(r.p10) : null));
    const p25 = rows.map((r) => (r.kind === "forecast" ? Number(r.p25) : null));
    const p50 = rows.map((r) => (r.kind === "forecast" ? Number(r.p50) : null));
    const p75 = rows.map((r) => (r.kind === "forecast" ? Number(r.p75) : null));
    const p90 = rows.map((r) => (r.kind === "forecast" ? Number(r.p90) : null));

    const bands = [
      ...bandSeries(p10, p90, "P10–P90", 0.12),
      ...bandSeries(p25, p75, "P25–P75", 0.18),
    ];

    const traj = [];
    if (showTrajectories) {
      for (let i = 0; i < 10; i++) {
        const key = `sample_${i}`;
        const s = rows.map((r) => (r.kind === "forecast" && r[key] != null ? Number(r[key]) : null));
        if (s.some((v) => v != null)) {
          traj.push({
            name: `traj_${i}`,
            type: "line",
            data: s,
            symbol: "none",
            lineStyle: { width: 1, opacity: 0.25 },
            emphasis: { disabled: true },
          });
        }
      }
    }

    return {
      tooltip: { trigger: "axis" },
      legend: { textStyle: { color: "rgba(255,255,255,0.7)" } },
      xAxis: { type: "category", data: x, axisLabel: { color: "rgba(255,255,255,0.65)" } },
      yAxis: {
        type: "value",
        axisLabel: { color: "rgba(255,255,255,0.65)" },
        splitLine: { lineStyle: { color: "rgba(255,255,255,0.08)" } },
      },
      grid: { left: 40, right: 30, top: 50, bottom: 45 },
      series: [
        ...bands,
        ...traj,
        { name: "Median (P50)", type: "line", data: p50, symbol: "none", lineStyle: { type: "dashed", width: 2, opacity: 0.85 } },
        { name: "Mean", type: "line", data: mean, smooth: true, symbolSize: 5, lineStyle: { width: 3 } },
      ],
    };
  }, [rows, showTrajectories]);

  return (
    <>
      <div className="headerRow">
        <div>
          <h2 style={{ margin: 0 }}>Forecast</h2>
          <div className="pill">
            SKU probabilistic forecast • uses Holt smoothing + optional seasonal decomposition + Monte Carlo
          </div>
        </div>
      </div>

      {/* SKU NAV BAR (the “navbar” you wanted) */}
      <SkuNavBar
        sku={sku}
        setSku={setSku}
        onRun={run}
        disabled={running}
        freq={freq}
        setFreq={setFreq}
        horizon={horizon}
        setHorizon={setHorizon}
        nSamples={nSamples}
        setNSamples={setNSamples}
        seed={seed}
        setSeed={setSeed}
        useSeasonal={useSeasonal}
        setUseSeasonal={setUseSeasonal}
        showTrajectories={showTrajectories}
        setShowTrajectories={setShowTrajectories}
      />

      {err ? <div className="err">{err}</div> : null}

      <div className="split" style={{ marginTop: 14 }}>
        <div className="card">
          <div className="cardTitle">Forecast Chart</div>
          <Chart option={option} />
        </div>

        <div className="card">
          <div className="cardTitle">Quick Summary</div>
          <div className="notice">
            <div><b>Method:</b> Holt smoothing (trend) + optional seasonal decomposition</div>
            <div><b>Uncertainty:</b> Monte Carlo sampling with horizon-growing std</div>
            <div style={{ marginTop: 10 }}>
              <b>Tip:</b> If bands are too wide, lower samples or adjust seed; if series is sparse, seasonal may not activate.
            </div>
          </div>

          <div style={{ marginTop: 14 }}>
            <div className="cardTitle">Rows</div>
            <div className="pill">{rows.length}</div>
          </div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 14 }}>
        <div className="cardTitle">Forecast Table</div>
        <table className="table">
          <thead>
            <tr>
              <th>Period</th>
              <th>Kind</th>
              <th>Mean</th>
              <th>P10</th>
              <th>P50</th>
              <th>P90</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                <td>{r.period}</td>
                <td>{r.kind}</td>
                <td>{Number(r.mean ?? 0).toFixed(2)}</td>
                <td>{r.p10 == null ? "—" : Number(r.p10).toFixed(2)}</td>
                <td>{r.p50 == null ? "—" : Number(r.p50).toFixed(2)}</td>
                <td>{r.p90 == null ? "—" : Number(r.p90).toFixed(2)}</td>
              </tr>
            ))}
            {!rows.length ? (
              <tr>
                <td colSpan={6} style={{ color: "rgba(255,255,255,0.65)" }}>
                  No forecast computed yet.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </>
  );
}
