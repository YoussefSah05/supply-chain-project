// SKU navigation and forecast control bar
// This component centralizes everything related to selecting a SKU
// and configuring forecast parameters before running the model.

import React, { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";

export default function SkuNavBar({
  // current selected SKU (shared with parent)
  sku,
  setSku,

  // trigger forecast execution
  onRun,
  disabled,

  // forecast parameters controlled by parent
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
  // list of available SKUs fetched from backend
  const [skus, setSkus] = useState([]);

  // simple loading flag for SKU fetch
  const [loading, setLoading] = useState(false);

  // load SKU list once on mount
  useEffect(() => {
    (async () => {
      try {
        setLoading(true);
        const list = await api.listSkus();
        setSkus(list);

        // auto-select first SKU if none is selected yet
        if (!sku && list.length) setSku(list[0]);
      } finally {
        setLoading(false);
      }
    })();

    // intentional: we only want this to run once
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // index of the currently selected SKU in the list
  // used for prev / next navigation
  const idx = useMemo(() => {
    if (!skus.length || !sku) return -1;
    return skus.indexOf(String(sku));
  }, [skus, sku]);

  // move to previous SKU in list
  function prev() {
    if (idx <= 0) return;
    setSku(skus[idx - 1]);
  }

  // move to next SKU in list
  function next() {
    if (idx < 0 || idx >= skus.length - 1) return;
    setSku(skus[idx + 1]);
  }

  return (
    <div className="skuBar">
      {/* Main SKU selector + navigation */}
      <div className="skuBarGroup skuBarLeft">
        <div className="skuLabel">SKU</div>

        {/* Free text input with datalist for quick search */}
        <input
          className="input skuInput"
          list="sku-list"
          value={sku}
          onChange={(e) => setSku(e.target.value)}
          placeholder={loading ? "Loading SKUs..." : "Search SKU..."}
        />

        {/* Native datalist for browser-level autocomplete */}
        <datalist id="sku-list">
          {skus.map((s) => (
            <option value={s} key={s} />
          ))}
        </datalist>

        {/* Sequential navigation through SKUs */}
        <button className="button secondary" onClick={prev} disabled={idx <= 0}>
          ← Prev
        </button>
        <button
          className="button secondary"
          onClick={next}
          disabled={idx < 0 || idx >= skus.length - 1}
        >
          Next →
        </button>

        {/* Position indicator */}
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

      {/* Scrollable SKU list for direct access */}
      <div className="skuListWrap">
        <div className="skuListLabel">SKU list</div>
        <div className="skuList">
          {skus.map((s) => (
            <button
              key={s}
              type="button"
              className={`skuListItem${s === sku ? " active" : ""}`}
              onClick={() => setSku(s)}
            >
              {s}
            </button>
          ))}

          {/* Loading / empty states */}
          {loading ? <div className="skuListEmpty">Loading SKUs...</div> : null}
          {!loading && !skus.length ? (
            <div className="skuListEmpty">No SKUs loaded.</div>
          ) : null}
        </div>
      </div>

      {/* Forecast configuration controls */}
      <div className="skuBarGroup skuBarRight">
        {/* Aggregation frequency */}
        <select
          className="select"
          value={freq}
          onChange={(e) => setFreq(e.target.value)}
        >
          <option value="W">Weekly</option>
          <option value="M">Monthly</option>
        </select>

        {/* Forecast horizon */}
        <input
          className="input"
          type="number"
          min={1}
          max={52}
          value={horizon}
          onChange={(e) => setHorizon(Number(e.target.value))}
          title="Horizon"
        />

        {/* Monte Carlo sample size */}
        <input
          className="input"
          type="number"
          min={100}
          max={5000}
          value={nSamples}
          onChange={(e) => setNSamples(Number(e.target.value))}
          title="Monte Carlo samples"
        />

        {/* Random seed for reproducibility */}
        <input
          className="input"
          type="number"
          value={seed}
          onChange={(e) => setSeed(Number(e.target.value))}
          title="Random seed"
        />

        {/* Optional seasonal component */}
        <label className="row">
          <input
            type="checkbox"
            checked={useSeasonal}
            onChange={(e) => setUseSeasonal(e.target.checked)}
          />
          Seasonal
        </label>

        {/* Toggle trajectory visualization */}
        <label className="row">
          <input
            type="checkbox"
            checked={showTrajectories}
            onChange={(e) => setShowTrajectories(e.target.checked)}
          />
          Trajectories
        </label>

        {/* Run forecast action */}
        <button className="button" onClick={onRun} disabled={disabled || !sku}>
          Run forecast
        </button>
      </div>
    </div>
  );
}
