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

  // Upload and schema state
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [uploadSuccess, setUploadSuccess] = useState("");
  const [schema, setSchema] = useState(null);
  const [showSchema, setShowSchema] = useState(false);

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

  async function loadSchema() {
    try {
      const s = await api.getTableSchema(active);
      setSchema(s);
    } catch (e) {
      console.error("Failed to load schema:", e);
    }
  }

  useEffect(() => {
    loadTable();
    loadSchema();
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
      await loadTable(); // Reload to show saved data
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

  async function handleFileUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    // Reset messages
    setUploadError("");
    setUploadSuccess("");
    setUploading(true);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const result = await api.uploadTableFile(active, formData);

      if (result.ok) {
        setUploadSuccess(
          `File uploaded successfully! ${result.rows} rows loaded. Dataset is now in override mode.`
        );
        await loadTable(); // Reload to show new data
        await refreshMode();
      } else {
        // Validation failed - show detailed error
        const validation = result.validation;
        let errorMsg = result.error || "Validation failed";
        
        if (validation.missing && validation.missing.length > 0) {
          errorMsg += `\n\nMissing columns: ${validation.missing.join(", ")}`;
          errorMsg += `\n\nRequired columns for ${active}: ${validation.required_columns.join(", ")}`;
        }
        
        if (validation.found_columns && validation.found_columns.length > 0) {
          errorMsg += `\n\nFound columns in your file: ${validation.found_columns.join(", ")}`;
        }

        setUploadError(errorMsg);
        setShowSchema(true); // Show schema guide on error
      }
    } catch (e) {
      setUploadError(`Upload failed: ${String(e)}`);
    } finally {
      setUploading(false);
      // Reset file input
      event.target.value = "";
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
            Mode: <b>{mode}</b> • Edit + Add/Remove rows • All edits work on copies (never modify original files)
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

      {/* Upload Section */}
      <div className="card" style={{ marginTop: 12 }}>
        <div className="cardTitle">Upload New Dataset</div>
        <div className="notice" style={{ marginBottom: 12 }}>
          Upload a CSV or TSV file to replace the current <b>{active}</b> table. The file must match the expected structure.
        </div>

        <div className="row" style={{ alignItems: "center", gap: 12 }}>
          <label className="button" style={{ cursor: "pointer", position: "relative" }}>
            <input
              type="file"
              accept=".csv,.tsv,.txt"
              onChange={handleFileUpload}
              disabled={uploading}
              style={{ position: "absolute", opacity: 0, width: 0, height: 0 }}
            />
            {uploading ? "Uploading..." : `📁 Upload ${active} File`}
          </label>

          <button
            className="button secondary"
            onClick={() => setShowSchema(!showSchema)}
            style={{ marginLeft: 8 }}
          >
            {showSchema ? "Hide" : "Show"} Expected Format
          </button>
        </div>

        {uploadSuccess && (
          <div className="card" style={{ marginTop: 12, borderColor: "rgba(34,197,94,0.35)", backgroundColor: "rgba(34,197,94,0.1)" }}>
            ✅ {uploadSuccess}
          </div>
        )}

        {uploadError && (
          <div className="err" style={{ marginTop: 12, whiteSpace: "pre-wrap" }}>
            ❌ {uploadError}
          </div>
        )}

        {/* Schema Guide */}
        {showSchema && schema && (
          <div className="card" style={{ marginTop: 12, backgroundColor: "rgba(59,130,246,0.1)", borderColor: "rgba(59,130,246,0.35)" }}>
            <div className="cardTitle">Expected Format for {active}</div>
            <div style={{ marginBottom: 12 }}>
              <div style={{ fontWeight: 600, marginBottom: 8 }}>Required Columns ({schema.required_columns.length}):</div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {schema.required_columns.map((col) => (
                  <span
                    key={col}
                    style={{
                      padding: "4px 12px",
                      borderRadius: 6,
                      backgroundColor: "rgba(34,197,94,0.2)",
                      color: "#7ee787",
                      fontSize: 12,
                      fontWeight: 600,
                    }}
                  >
                    {col}
                  </span>
                ))}
              </div>
            </div>

            {schema.all_columns && schema.all_columns.length > schema.required_columns.length && (
              <div style={{ marginBottom: 12 }}>
                <div style={{ fontWeight: 600, marginBottom: 8 }}>All Columns ({schema.all_columns.length}):</div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                  {schema.all_columns.map((col) => (
                    <span
                      key={col}
                      style={{
                        padding: "4px 12px",
                        borderRadius: 6,
                        backgroundColor: schema.required_columns.includes(col)
                          ? "rgba(34,197,94,0.2)"
                          : "rgba(255,255,255,0.1)",
                        color: schema.required_columns.includes(col) ? "#7ee787" : "rgba(255,255,255,0.7)",
                        fontSize: 12,
                      }}
                    >
                      {col}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {schema.sample_row && Object.keys(schema.sample_row).length > 0 && (
              <div>
                <div style={{ fontWeight: 600, marginBottom: 8 }}>Sample Row (from current dataset):</div>
                <div style={{ fontSize: 12, fontFamily: "monospace", backgroundColor: "rgba(0,0,0,0.3)", padding: 12, borderRadius: 6, overflowX: "auto" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse" }}>
                    <thead>
                      <tr>
                        {schema.required_columns.map((col) => (
                          <th key={col} style={{ textAlign: "left", padding: "4px 8px", borderBottom: "1px solid rgba(255,255,255,0.2)" }}>
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        {schema.required_columns.map((col) => (
                          <td key={col} style={{ padding: "4px 8px", color: "rgba(255,255,255,0.8)" }}>
                            {String(schema.sample_row[col] || "")}
                          </td>
                        ))}
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            <div className="notice" style={{ marginTop: 12 }}>
              💡 <b>Tips:</b> Your file can be CSV or TSV format. All required columns must be present. Additional columns are allowed but will be ignored. The file will replace the current {active} table data.
            </div>
          </div>
        )}
      </div>

      {/* Table Selection and Editor */}
      <div className="card" style={{ marginTop: 12 }}>
        <div className="row">
          {TABLES.map((t) => (
            <button
              key={t}
              className={`button secondary ${active === t ? "activeBtn" : ""}`}
              onClick={() => {
                setActive(t);
                setShowSchema(false);
                setUploadError("");
                setUploadSuccess("");
              }}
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
            Tip: click a row checkbox → remove. Required columns are marked with *. All edits work on copies.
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
