import React, { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";

const TABLES = ["Orders", "SKU", "Catalog", "StockOuts"];

function isRequired(col, requiredCols) {
  return requiredCols.includes(col);
}

export default function DataManager() {
  const [mode, setMode] = useState("embedded");
  const [active, setActive] = useState("Orders");
  const [limit, setLimit] = useState(200);

  const [columns, setColumns] = useState([]);
  const [requiredCols, setRequiredCols] = useState([]);
  const [rows, setRows] = useState([]);

  const [selected, setSelected] = useState(new Set()); // holds row indexes currently checked
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  async function refreshMode() {
    const m = await api.mode();
    setMode(m.mode);
  }

  async function loadTable() {
    try {
      setErr("");
      setMsg("");

      // backend returns { columns, required_columns, rows }
      const t = await api.getTable(active, limit);
      setColumns(t.columns);
      setRequiredCols(t.required_columns);
      setRows(t.rows);

      // selection is index-based, so reset it whenever the dataset changes
      setSelected(new Set());

      await refreshMode();
    } catch (e) {
      setErr(String(e));
    }
  }

  useEffect(() => {
    loadTable();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, limit]);

  function updateCell(rowIdx, col, value) {
    // do a shallow copy so React sees the row as changed
    setRows((prev) => {
      const next = [...prev];
      next[rowIdx] = { ...next[rowIdx], [col]: value };
      return next;
    });
  }

  function addRow() {
    // build a blank row with the current table schema
    const blank = {};
    columns.forEach((c) => (blank[c] = ""));
    setRows((prev) => [blank, ...prev]);
  }

  function removeSelected() {
    if (selected.size === 0) return;

    // selected stores indexes, so filter by index
    setRows((prev) => prev.filter((_, i) => !selected.has(i)));
    setSelected(new Set());
  }

  function toggleRow(i) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(i)) next.delete(i);
      else next.add(i);
      return next;
    });
  }

  async function save() {
    try {
      setErr("");
      setMsg("Saving…");

      // frontend guard: make sure required keys exist before sending
      const fixed = rows.map((r) => {
        const obj = { ...r };
        requiredCols.forEach((c) => {
          if (!(c in obj)) obj[c] = "";
        });
        return obj;
      });

      const res = await api.saveTable(active, fixed);
      setMsg(`Saved ${active}. Rows: ${res.rows}. Mode: ${res.mode}`);
      await refreshMode();
    } catch (e) {
      setErr(String(e));
      setMsg("");
    }
  }

  async function reset() {
    try {
      setErr("");
      setMsg("Resetting…");

      await api.resetData();
      await loadTable();

      setMsg("Reset done. Using embedded dataset.");
    } catch (e) {
      setErr(String(e));
    }
  }

  const requiredWarning = useMemo(() => {
    // mostly helpful if someone uploads a CSV missing expected fields
    const missing = requiredCols.filter((c) => !columns.includes(c));
    return missing.length ? `Missing required columns: ${missing.join(", ")}` : "";
  }, [columns, requiredCols]);

  return (
    <>
      <div className="headerRow">
        <div>
          <h2 style={{ margin: 0 }}>Data Manager</h2>
          <div className="pill">
            Mode: <b>{mode}</b> • Edit + Add/Remove rows • Save becomes active dataset
          </div>
        </div>
        <div className="row">
          <button className="button danger" onClick={reset}>
            Reset to Embedded
          </button>
        </div>
      </div>

      {err ? <div className="err">{err}</div> : null}
      {msg ? <div className="card" style={{ borderColor: "rgba(34,197,94,0.35)" }}>{msg}</div> : null}

      <div className="card" style={{ marginTop: 12 }}>
        <div className="row">
          {TABLES.map((t) => (
            <button
              key={t}
              className={`button secondary ${active === t ? "activeBtn" : ""}`}
              onClick={() => setActive(t)}
            >
              {t}
            </button>
          ))}

          <div style={{ flex: 1 }} />

          <span className="pill">Rows shown</span>
          <input
            className="input"
            style={{ width: 110 }}
            type="number"
            min={50}
            max={2000}
            value={limit}
            onChange={(e) => setLimit(Number(e.target.value))}
          />
          <button className="button" onClick={loadTable}>Reload</button>
        </div>

        {requiredWarning ? <div className="err" style={{ marginTop: 10 }}>{requiredWarning}</div> : null}

        <div className="row" style={{ marginTop: 12 }}>
          <button className="button" onClick={addRow}>+ Add row</button>
          <button className="button secondary" onClick={removeSelected} disabled={selected.size === 0}>
            − Remove selected ({selected.size})
          </button>
          <button className="button" onClick={save}>Save {active}</button>

          <div className="notice">
            Tip: click a row checkbox → remove. Required columns are marked.
          </div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <div className="cardTitle">{active} editor</div>

        <div style={{ overflowX: "auto" }}>
          <table className="table">
            <thead>
              <tr>
                <th style={{ width: 42 }}></th>
                {columns.map((c) => (
                  <th key={c}>
                    {c} {isRequired(c, requiredCols) ? <span style={{ color: "#7ee787" }}>*</span> : null}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i}>
                  <td>
                    <input type="checkbox" checked={selected.has(i)} onChange={() => toggleRow(i)} />
                  </td>
                  {columns.map((c) => (
                    <td key={c}>
                      <input
                        className="input"
                        style={{ width: 180, padding: "6px 8px" }}
                        value={r?.[c] ?? ""}
                        onChange={(e) => updateCell(i, c, e.target.value)}
                      />
                    </td>
                  ))}
                </tr>
              ))}
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={columns.length + 1} style={{ color: "rgba(255,255,255,0.65)" }}>
                    No rows.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
