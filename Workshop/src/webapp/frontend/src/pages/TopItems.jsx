import React, { useEffect, useState } from "react";
import { api } from "../api.js";

export default function TopItems() {
  const [n, setN] = useState(10);
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    (async () => {
      try {
        setErr("");
        const r = await api.topItems(n);
        setRows(r);
      } catch (e) {
        setErr(String(e));
      }
    })();
  }, [n]);

  return (
    <>
      <div className="headerRow">
        <div>
          <h2 style={{ margin: 0 }}>Top Items</h2>
          <div className="pill">By revenue</div>
        </div>
        <div className="row">
          <input className="input" type="number" min={1} max={100} value={n} onChange={(e) => setN(Number(e.target.value))} />
        </div>
      </div>

      {err ? <div className="err">{err}</div> : null}

      <div className="card">
        <table className="table">
          <thead>
            <tr>
              <th>Ref</th>
              <th>Category</th>
              <th>Brand</th>
              <th>Supplier</th>
              <th>Total Units</th>
              <th>Total Revenue</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, idx) => (
              <tr key={idx}>
                <td>{r.Ref}</td>
                <td>{r.Category ?? "—"}</td>
                <td>{r.Brand ?? "—"}</td>
                <td>{r.Supplier ?? "—"}</td>
                <td>{Number(r.total_units).toFixed(0)}</td>
                <td>{Number(r.total_revenue).toFixed(2)}</td>
              </tr>
            ))}
            {rows.length === 0 ? (
              <tr><td colSpan={6} style={{ color: "rgba(255,255,255,0.65)" }}>No data.</td></tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </>
  );
}
