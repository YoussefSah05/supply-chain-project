import React, { useContext, useMemo, useRef, useEffect, useState } from "react";
import * as echarts from "echarts";
import { api } from "../api.js";
import SkuNavBar from "../components/SkuNavBar.jsx";
import { SkuContext } from "../main.jsx";
import { formatCompact } from "../utils/format.js";

// simple ECharts wrapper to handle lifecycle + resize
function Chart({ option }) {
  const ref = useRef(null);

  useEffect(() => {
    if (!ref.current) return;

    const chart = echarts.init(ref.current);
    chart.setOption(option);

    // resize chart with window
    const onResize = () => chart.resize();
    window.addEventListener("resize", onResize);

    return () => {
      window.removeEventListener("resize", onResize);
      chart.dispose();
    };
  }, [option]);

  return <div ref={ref} style={{ height: 460, width: "100%" }} />;
}

// helper to build shaded confidence bands
function bandSeries(low, high, name, opacity) {
  const diff = high.map((h, i) =>
    h == null || low[i] == null ? null : h - low[i]
  );

  return [
    // invisible baseline
    {
      name: `${name}-low`,
      type: "line",
      data: low,
      stack: name,
      symbol: "none",
      lineStyle: { opacity: 0 },
    },
    // visible area band
    {
      name,
      type: "line",
      data: diff,
      stack: name,
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { opacity },
    },
  ];
}

export default function Forecast() {
  // SKU shared across pages
  const { sku: skuFromCtx, setSku: setSkuInCtx } = useContext(SkuContext);

  // local controls
  const [sku, setSku] = useState(skuFromCtx || "");
  const [freq, setFreq] = useState("W");
  const [horizon, setHorizon] = useState(12);
  const [nSamples, setNSamples] = useState(250);
  const [seed, setSeed] = useState(42);
  const [useSeasonal, setUseSeasonal] = useState(true);
  const [showTrajectories, setShowTrajectories] = useState(false);

  const [rows, setRows] = useState([]);
  const [running, setRunning] = useState(false);
  const [err, setErr] = useState("");

  // pull SKU from context if changed elsewhere
  useEffect(() => {
    if (skuFromCtx && skuFromCtx !== sku) setSku(skuFromCtx);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [skuFromCtx]);

  // push SKU back to context when user changes it here
  useEffect(() => {
    if (sku && sku !== skuFromCtx) setSkuInCtx(sku);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sku]);

  // call backend forecast endpoint
  const run = async () => {
    try {
      setErr("");
      setRunning(true);

      const r = await api.forecast({
        sku,
        freq,
        horizon,
        n_samples: nSamples,
        seed,
        use_seasonal: useSeasonal,
      });

      setRows(r);
    } catch (e) {
      setErr(String(e));
    } finally {
      setRunning(false);
    }
  };

  // build chart config from forecast rows
  const option = useMemo(() => {
    const x = rows.map((r) => r.period);

    const mean = rows.map((r) => r.mean);
    const p10 = rows.map((r) => r.p10);
    const p25 = rows.map((r) => r.p25);
    const p50 = rows.map((r) => r.p50);
    const p75 = rows.map((r) => r.p75);
    const p90 = rows.map((r) => r.p90);

    const bands = [];
    const traj = [];

    // optional Monte Carlo paths
    if (showTrajectories && Array.isArray(rows[0]?.samples)) {
      for (let i = 0; i < Math.min(rows[0].samples.length, 20); i++) {
        const s = rows.map((r) => r.samples?.[i]);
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

    return {
      tooltip: { trigger: "axis" },
      legend: { textStyle: { color: "rgba(255,255,255,0.7)" } },
      xAxis: {
        type: "category",
        data: x,
        axisLabel: { color: "rgba(255,255,255,0.65)" },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "rgba(255,255,255,0.65)" },
        splitLine: { lineStyle: { color: "rgba(255,255,255,0.08)" } },
      },
      grid: { left: 40, right: 30, top: 50, bottom: 45 },
      series: [
        ...bands,
        ...traj,
        { name: "P10", type: "line", data: p10, symbol: "none", lineStyle: { type: "dotted", opacity: 0.6 } },
        { name: "P25", type: "line", data: p25, symbol: "none", lineStyle: { type: "dashed", opacity: 0.65 } },
        { name: "Median (P50)", type: "line", data: p50, symbol: "none", lineStyle: { type: "dashed", width: 2 } },
        { name: "P75", type: "line", data: p75, symbol: "none", lineStyle: { type: "dashed", opacity: 0.65 } },
        { name: "P90", type: "line", data: p90, symbol: "none", lineStyle: { type: "dotted", opacity: 0.6 } },
        { name: "Mean", type: "line", data: mean, smooth: true, lineStyle: { width: 3 } },
      ],
    };
  }, [rows, showTrajectories]);

  return (
    <>
      <div className="headerRow">
        <div>
          <div className="eyebrow">Probabilistic Demand</div>
          <h2 className="pageTitle">Forecast</h2>
          <div className="pill">
            SKU probabilistic forecast • Holt + seasonal + Monte Carlo
          </div>
        </div>
      </div>

      {/* SKU selector + parameters */}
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
            <div><b>Method:</b> Holt smoothing + optional seasonality</div>
            <div><b>Uncertainty:</b> Monte Carlo sampling</div>
          </div>

          <div style={{ marginTop: 14 }}>
            <div className="cardTitle">Rows</div>
            <div className="pill">
              {formatCompact(rows.length, { maximumFractionDigits: 0 })}
            </div>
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
              <th>P25</th>
              <th>P50</th>
              <th>P75</th>
              <th>P90</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                <td>{r.period}</td>
                <td>{r.kind}</td>
                <td>{formatCompact(r.mean ?? 0)}</td>
                <td>{r.p10 == null ? "—" : formatCompact(r.p10)}</td>
                <td>{r.p25 == null ? "—" : formatCompact(r.p25)}</td>
                <td>{r.p50 == null ? "—" : formatCompact(r.p50)}</td>
                <td>{r.p75 == null ? "—" : formatCompact(r.p75)}</td>
                <td>{r.p90 == null ? "—" : formatCompact(r.p90)}</td>
              </tr>
            ))}
            {!rows.length && (
              <tr>
                <td colSpan={8} style={{ color: "rgba(255,255,255,0.65)" }}>
                  No forecast computed yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
