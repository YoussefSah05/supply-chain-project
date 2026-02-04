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

export default function Suppliers() {
  const [summary, setSummary] = useState(null);
  const [performance, setPerformance] = useState([]);
  const [leadTimes, setLeadTimes] = useState([]);
  const [ranking, setRanking] = useState([]);
  const [risk, setRisk] = useState([]);
  const [err, setErr] = useState("");

  // Load supplier data
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        setErr("");
        const [summaryRes, performanceRes, leadTimesRes, rankingRes, riskRes] = await Promise.all([
          api.supplierSummary(),
          api.supplierPerformance(),
          api.supplierLeadTimes(),
          api.supplierRanking(),
          api.supplierRisk(),
        ]);
        if (!active) return;
        setSummary(summaryRes);
        setPerformance(performanceRes);
        setLeadTimes(leadTimesRes);
        setRanking(rankingRes);
        setRisk(riskRes);
      } catch (e) {
        if (!active) return;
        setErr(String(e));
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  // Revenue distribution chart
  const revenueOption = useMemo(() => {
    if (!performance.length) {
      return {
        title: {
          text: "No supplier data",
          left: "center",
          textStyle: { color: "rgba(255,255,255,0.75)" },
        },
      };
    }

    const top10 = performance.slice(0, 10);

    return {
      tooltip: { trigger: "axis" },
      xAxis: {
        type: "category",
        data: top10.map((s) => s.Supplier),
        axisLabel: { color: "rgba(255,255,255,0.65)", rotate: 45 },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "rgba(255,255,255,0.65)" },
      },
      series: [
        {
          name: "Revenue",
          type: "bar",
          data: top10.map((s) => s.total_revenue || 0),
          itemStyle: { color: "#3b82f6" },
        },
      ],
      grid: { left: 40, right: 30, top: 40, bottom: 80 },
    };
  }, [performance]);

  const revenueRef = useEChart(revenueOption, [revenueOption]);

  // Risk distribution chart
  const riskOption = useMemo(() => {
    if (!summary?.risk_breakdown) {
      return {
        title: {
          text: "No risk data",
          left: "center",
          textStyle: { color: "rgba(255,255,255,0.75)" },
        },
      };
    }

    const breakdown = summary.risk_breakdown;
    const colors = { High: "#ef4444", Medium: "#f59e0b", Low: "#22c55e" };

    return {
      tooltip: { trigger: "item" },
      legend: {
        bottom: 0,
        textStyle: { color: "rgba(255,255,255,0.7)" },
      },
      series: [
        {
          name: "Risk Level",
          type: "pie",
          radius: "60%",
          data: Object.entries(breakdown).map(([level, count]) => ({
            value: count,
            name: level,
            itemStyle: { color: colors[level] || "#6b7280" },
          })),
        },
      ],
    };
  }, [summary]);

  const riskRef = useEChart(riskOption, [riskOption]);

  // High risk suppliers
  const highRiskSuppliers = useMemo(() => {
    return risk.filter((r) => r.risk_level === "High" || r.risk_level === "Medium");
  }, [risk]);

  return (
    <>
      <div className="headerRow">
        <div>
          <div className="eyebrow">Supplier Performance</div>
          <h2 className="pageTitle">Supplier Performance Dashboard</h2>
          <div className="pillGroup">
            <div className="pill">Performance metrics & ranking</div>
            <div className="pill subtle">Risk analysis & lead times</div>
          </div>
        </div>
      </div>

      {err ? <div className="err">{err}</div> : null}

      {/* Summary KPIs */}
      <div className="grid kpis">
        <div className="card statCard">
          <div className="cardTitle">Total Suppliers</div>
          <div className="cardValue">
            {summary ? formatCompact(summary.total_suppliers, { maximumFractionDigits: 0 }) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Total Revenue</div>
          <div className="cardValue">
            {summary ? formatCompact(summary.total_revenue) : "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">Top Supplier</div>
          <div className="cardValue" style={{ fontSize: 18 }}>
            {summary?.top_supplier?.name || "—"}
          </div>
          <div style={{ fontSize: 12, color: "rgba(255,255,255,0.65)", marginTop: 4 }}>
            Score: {summary?.top_supplier?.score?.toFixed(2) || "—"}
          </div>
        </div>

        <div className="card statCard">
          <div className="cardTitle">High Risk Suppliers</div>
          <div className="cardValue" style={{ color: "#ef4444" }}>
            {formatCompact(highRiskSuppliers.length, { maximumFractionDigits: 0 })}
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid insights" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="cardTitle">Top 10 Suppliers by Revenue</div>
          <div style={{ height: 360 }} ref={revenueRef} />
        </div>

        <div className="card">
          <div className="cardTitle">Risk Level Distribution</div>
          <div className="chartShell" ref={riskRef} />
        </div>
      </div>

      {/* High Risk Alert */}
      {highRiskSuppliers.length > 0 && (
        <div className="card" style={{ marginTop: 16, border: "2px solid #ef4444" }}>
          <div className="cardTitle" style={{ color: "#ef4444" }}>
            ⚠️ High Risk Suppliers ({highRiskSuppliers.length})
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>Supplier</th>
                <th>Risk Level</th>
                <th>Risk Score</th>
                <th>Risk Factors</th>
              </tr>
            </thead>
            <tbody>
              {highRiskSuppliers.map((r, idx) => (
                <tr key={idx}>
                  <td>{r.Supplier}</td>
                  <td>
                    <span
                      style={{
                        padding: "2px 8px",
                        borderRadius: 4,
                        backgroundColor: r.risk_level === "High" ? "#ef4444" : "#f59e0b",
                        color: "white",
                        fontSize: 11,
                      }}
                    >
                      {r.risk_level}
                    </span>
                  </td>
                  <td>{(r.risk_score * 100).toFixed(0)}%</td>
                  <td>{r.risk_factors}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Supplier Ranking */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Supplier Ranking</div>
        <table className="table">
          <thead>
            <tr>
              <th>Rank</th>
              <th>Supplier</th>
              <th>Total Revenue</th>
              <th>Reliability Score</th>
              <th>Orders</th>
              <th>Avg Order Value</th>
              <th>Lead Time (days)</th>
              <th>Overall Score</th>
            </tr>
          </thead>
          <tbody>
            {ranking.map((r, idx) => (
              <tr key={idx}>
                <td>
                  <span
                    style={{
                      padding: "2px 8px",
                      borderRadius: 4,
                      backgroundColor: r.rank <= 3 ? "#22c55e" : "#6b7280",
                      color: "white",
                      fontSize: 11,
                      fontWeight: 600,
                    }}
                  >
                    #{r.rank}
                  </span>
                </td>
                <td>{r.Supplier}</td>
                <td>{formatCompact(r.total_revenue)}</td>
                <td>{(r.reliability_score * 100).toFixed(0)}%</td>
                <td>{formatCompact(r.nb_orders, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.avg_order_value)}</td>
                <td>{r.estimated_lead_time_days?.toFixed(1) || "—"}</td>
                <td>{(r.overall_score * 100).toFixed(1)}%</td>
              </tr>
            ))}
            {ranking.length === 0 && (
              <tr>
                <td colSpan={8} style={{ color: "rgba(255,255,255,0.65)" }}>
                  No supplier data available.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Performance Details */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Supplier Performance Details</div>
        <table className="table">
          <thead>
            <tr>
              <th>Supplier</th>
              <th>Total Revenue</th>
              <th>Total Units</th>
              <th>Orders</th>
              <th>Avg Order Value</th>
              <th>Items</th>
              <th>SKUs</th>
              <th>Avg Buy Price</th>
              <th>Stock on Order Value</th>
            </tr>
          </thead>
          <tbody>
            {performance.map((r, idx) => (
              <tr key={idx}>
                <td>{r.Supplier}</td>
                <td>{formatCompact(r.total_revenue)}</td>
                <td>{formatCompact(r.total_units, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.nb_orders, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.avg_order_value)}</td>
                <td>{formatCompact(r.nb_items, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.nb_skus, { maximumFractionDigits: 0 })}</td>
                <td>{formatCompact(r.avg_buy_price)}</td>
                <td>{formatCompact(r.stock_on_order_value)}</td>
              </tr>
            ))}
            {performance.length === 0 && (
              <tr>
                <td colSpan={9} style={{ color: "rgba(255,255,255,0.65)" }}>
                  No performance data available.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Lead Times */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Lead Time Analysis</div>
        <table className="table">
          <thead>
            <tr>
              <th>Supplier</th>
              <th>Est. Lead Time (days)</th>
              <th>Std Deviation</th>
              <th>Samples</th>
              <th>Reliability Score</th>
            </tr>
          </thead>
          <tbody>
            {leadTimes.map((r, idx) => (
              <tr key={idx}>
                <td>{r.Supplier}</td>
                <td>{r.estimated_lead_time_days?.toFixed(1) || "—"}</td>
                <td>{r.lead_time_std?.toFixed(1) || "—"}</td>
                <td>{formatCompact(r.nb_samples, { maximumFractionDigits: 0 })}</td>
                <td>{(r.reliability_score * 100).toFixed(0)}%</td>
              </tr>
            ))}
            {leadTimes.length === 0 && (
              <tr>
                <td colSpan={5} style={{ color: "rgba(255,255,255,0.65)" }}>
                  No lead time data available.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
