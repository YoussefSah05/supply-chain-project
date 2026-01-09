import React, { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";

/**
 * SKU navigation bar
 * - Loads SKU list from backend
 * - Searchable input via datalist (simple, no extra libs)
 * - Prev/Next navigation across the SKU list
 */
export default function SkuNavBar({
  sku,
  setSku,
  onRun,
  disabled,
  freq,
  setFreq,
  horizon,
  setHorizon,
  nSamples,
  setNSamples,
  seed,
  setSeed,
  useSeasonal,
  setUseSeasonal,
  showTrajectories,
  setShowTrajectories,
}) {
  const [skus, setSkus] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        setLoading(true);
        const list = await api.listSkus();
        setSkus(list);
        if (!sku && list.length) setSku(list[0]);
      } finally {
        setLoading(false);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const idx = useMemo(() => {
    if (!skus.length || !sku) return -1;
    return skus.indexOf(String(sku));
  }, [skus, sku]);

  function prev() {
    if (idx <= 0) return;
    setSku(skus[idx - 1]);
  }

  function next() {
    if (idx < 0 || idx >= skus.length - 1) return;
    setSku(skus[idx + 1]);
  }

  return (
    <div className="skuBar">
      <div className="skuBarLeft">
        <div className="skuLabel">SKU</div>
        <input
          className="input skuInput"
          list="sku-list"
          value={sku}
          onChange={(e) => setSku(e.target.value)}
          placeholder={loading ? "Loading SKUs..." : "Search SKU..."}
        />
        <datalist id="sku-list">
          {skus.map((s) => (
            <option value={s} key={s} />
          ))}
        </datalist>

        <button className="button secondary" onClick={prev} disabled={idx <= 0}>
          ← Prev
        </button>
        <button className="button secondary" onClick={next} disabled={idx < 0 || idx >= skus.length - 1}>
          Next →
        </button>

        <div className="pill">
          {skus.length ? (
            <>
              <b>{idx >= 0 ? idx + 1 : "?"}</b> / {skus.length}
            </>
          ) : (
            "No SKU list"
          )}
        </div>
      </div>

      <div className="skuBarRight">
        <select className="select" value={freq} onChange={(e) => setFreq(e.target.value)}>
          <option value="W">Weekly</option>
          <option value="M">Monthly</option>
        </select>

        <input
          className="input"
          type="number"
          min={1}
          max={52}
          value={horizon}
          onChange={(e) => setHorizon(Number(e.target.value))}
          title="Horizon"
        />

        <input
          className="input"
          type="number"
          min={100}
          max={5000}
          value={nSamples}
          onChange={(e) => setNSamples(Number(e.target.value))}
          title="Monte Carlo samples"
        />

        <input
          className="input"
          type="number"
          min={0}
          value={seed}
          onChange={(e) => setSeed(Number(e.target.value))}
          title="Random seed"
        />

        <label className="pill" style={{ cursor: "pointer" }}>
          <input type="checkbox" checked={useSeasonal} onChange={(e) => setUseSeasonal(e.target.checked)} />
          &nbsp;Seasonal
        </label>

        <label className="pill" style={{ cursor: "pointer" }}>
          <input type="checkbox" checked={showTrajectories} onChange={(e) => setShowTrajectories(e.target.checked)} />
          &nbsp;Traj
        </label>

        <button className="button" onClick={onRun} disabled={disabled || !sku}>
          {disabled ? "Running..." : "Run"}
        </button>
      </div>
    </div>
  );
}
