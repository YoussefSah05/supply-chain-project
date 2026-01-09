import React, { useEffect, useMemo, useState } from "react";
import DeckGL from "@deck.gl/react";
import { Map } from "react-map-gl/maplibre";
import { ArcLayer, ColumnLayer } from "@deck.gl/layers";
import { api } from "../api.js";

import "maplibre-gl/dist/maplibre-gl.css";

function fmt(n, digits = 2) {
  if (n == null || Number.isNaN(Number(n))) return "—";
  return Number(n).toFixed(digits);
}

export default function FlowsMap() {
  const [start, setStart] = useState("2024-01-01");
  const [end, setEnd] = useState("2024-12-31");
  const [topN, setTopN] = useState(80);

  const [payload, setPayload] = useState({ shop_nodes: [], supplier_nodes: [], flows: [] });
  const [err, setErr] = useState("");

  const [viewState, setViewState] = useState({
    longitude: 2.3522,
    latitude: 48.8566,
    zoom: 4.6,
    pitch: 55,
    bearing: -15,
  });

  // Hover state
  const [hoverInfo, setHoverInfo] = useState(null); // {x, y, layerId, object}
  const [selected, setSelected] = useState(null);   // click selection

  function toNum(x) {
    const v = Number(x);
    return Number.isFinite(v) ? v : null;
  }

  async function run() {
    try {
      setErr("");
      const r = await api.flows(start, end, topN);

      // Normalize numeric fields for safety
      const clean = {
        shop_nodes: (r.shop_nodes ?? [])
          .map((n) => ({
            ...n,
            lat: toNum(n.lat),
            lon: toNum(n.lon),
            height: toNum(n.height) ?? 0,
            stock: toNum(n.stock) ?? 0,
          }))
          .filter((n) => n.lat !== null && n.lon !== null),

        supplier_nodes: (r.supplier_nodes ?? [])
          .map((n) => ({
            ...n,
            lat: toNum(n.lat),
            lon: toNum(n.lon),
            height: toNum(n.height) ?? 0,
            stock: toNum(n.stock) ?? 0,
          }))
          .filter((n) => n.lat !== null && n.lon !== null),

        flows: (r.flows ?? [])
          .map((f) => ({
            ...f,
            src_lat: toNum(f.src_lat),
            src_lon: toNum(f.src_lon),
            dst_lat: toNum(f.dst_lat),
            dst_lon: toNum(f.dst_lon),
            arc_width: toNum(f.arc_width) ?? 2,
            delivery_qty: toNum(f.delivery_qty ?? f.DeliveryQty) ?? 0,
            revenue: toNum(f.revenue ?? f.Revenue) ?? 0,
            lines: toNum(f.lines ?? f.Lines) ?? 0,
            supplier: String(f.supplier ?? f.Supplier ?? ""),
            shop: String(f.shop ?? f.Loc ?? ""),
          }))
          .filter((f) => f.src_lat !== null && f.src_lon !== null && f.dst_lat !== null && f.dst_lon !== null),
      };

      setPayload(clean);

      // Recenter view to data
      const all = [...clean.shop_nodes, ...clean.supplier_nodes];
      if (all.length) {
        const lats = all.map((n) => n.lat);
        const lons = all.map((n) => n.lon);
        const lat = (Math.min(...lats) + Math.max(...lats)) / 2;
        const lon = (Math.min(...lons) + Math.max(...lons)) / 2;
        setViewState((vs) => ({ ...vs, latitude: lat, longitude: lon }));
      }
    } catch (e) {
      setErr(String(e));
    }
  }

  useEffect(() => {
  (async () => {
    try {
      const r = await api.getDateRange();
      if (r?.min && r?.max) {
        setStart(r.min);
        setEnd(r.max);
      }
    } catch {
    } finally {
      run();
    }
  })();
  // eslint-disable-next-line react-hooks/exhaustive-deps
}, []);

  // Helper to decide if object is hovered/selected
  const hoveredKey = useMemo(() => {
    if (!hoverInfo?.object) return null;
    return `${hoverInfo.layerId}:${hoverInfo.object.id ?? hoverInfo.object.supplier ?? ""}:${hoverInfo.object.shop ?? ""}`;
  }, [hoverInfo]);

  const selectedKey = useMemo(() => {
    if (!selected?.object) return null;
    return `${selected.layerId}:${selected.object.id ?? selected.object.supplier ?? ""}:${selected.object.shop ?? ""}`;
  }, [selected]);

  const layers = useMemo(() => {
    const shops = payload.shop_nodes ?? [];
    const suppliers = payload.supplier_nodes ?? [];
    const flows = payload.flows ?? [];

    const shopColumns = new ColumnLayer({
      id: "shop-columns",
      data: shops,
      diskResolution: 24,
      radius: 7000,
      extruded: true,
      elevationScale: 1,
      getPosition: (d) => [d.lon, d.lat],
      getElevation: (d) => d.height ?? 0,
      getFillColor: (d) => {
        const key = `shop-columns:${d.id}`;
        const isHot = key === hoveredKey || key === selectedKey;
        return isHot ? [34, 197, 94, 240] : [34, 197, 94, 160];
      },
      pickable: true,
      autoHighlight: false,
      onHover: (info) => setHoverInfo(info.object ? { ...info, layerId: "shop-columns" } : null),
      onClick: (info) => setSelected(info.object ? { ...info, layerId: "shop-columns" } : null),
    });

    const supplierColumns = new ColumnLayer({
      id: "supplier-columns",
      data: suppliers,
      diskResolution: 24,
      radius: 9000,
      extruded: true,
      elevationScale: 1,
      getPosition: (d) => [d.lon, d.lat],
      getElevation: (d) => d.height ?? 0,
      getFillColor: (d) => {
        const key = `supplier-columns:${d.id}`;
        const isHot = key === hoveredKey || key === selectedKey;
        return isHot ? [124, 92, 255, 240] : [124, 92, 255, 160];
      },
      pickable: true,
      autoHighlight: false,
      onHover: (info) => setHoverInfo(info.object ? { ...info, layerId: "supplier-columns" } : null),
      onClick: (info) => setSelected(info.object ? { ...info, layerId: "supplier-columns" } : null),
    });

    const arcs = new ArcLayer({
      id: "flows-arcs",
      data: flows,
      getSourcePosition: (d) => [d.src_lon, d.src_lat],
      getTargetPosition: (d) => [d.dst_lon, d.dst_lat],
      getWidth: (d) => {
        const key = `flows-arcs:${d.supplier}:${d.shop}`;
        const isHot = key === hoveredKey || key === selectedKey;
        return isHot ? (d.arc_width ?? 2) * 2.2 : (d.arc_width ?? 2);
      },
      getSourceColor: (d) => {
        const key = `flows-arcs:${d.supplier}:${d.shop}`;
        const isHot = key === hoveredKey || key === selectedKey;
        return isHot ? [255, 255, 255, 240] : [124, 92, 255, 200];
      },
      getTargetColor: (d) => {
        const key = `flows-arcs:${d.supplier}:${d.shop}`;
        const isHot = key === hoveredKey || key === selectedKey;
        return isHot ? [255, 255, 255, 240] : [34, 197, 94, 200];
      },
      pickable: true,
      autoHighlight: false,
      onHover: (info) => setHoverInfo(info.object ? { ...info, layerId: "flows-arcs" } : null),
      onClick: (info) => setSelected(info.object ? { ...info, layerId: "flows-arcs" } : null),
    });

    return [arcs, supplierColumns, shopColumns];
  }, [payload, hoveredKey, selectedKey]);

  // Tooltip content differs by layer type
  function renderTooltip(info) {
    if (!info?.object) return null;

    const { x, y, layerId, object } = info;

    let title = "";
    let rows = [];

    if (layerId === "supplier-columns") {
      title = `Supplier: ${object.id}`;
      rows = [
        ["Type", "Supplier node"],
        ["Stock on order", fmt(object.stock, 0)],
        ["Height", fmt(object.height, 0)],
        ["Lat/Lon", `${fmt(object.lat, 4)} / ${fmt(object.lon, 4)}`],
      ];
    } else if (layerId === "shop-columns") {
      title = `Shop: ${object.id}`;
      rows = [
        ["Type", "Shop node"],
        ["Stock on hand", fmt(object.stock, 0)],
        ["Height", fmt(object.height, 0)],
        ["Lat/Lon", `${fmt(object.lat, 4)} / ${fmt(object.lon, 4)}`],
      ];
    } else if (layerId === "flows-arcs") {
      title = `Flow: ${object.supplier} → ${object.shop}`;
      rows = [
        ["Type", "Lane"],
        ["Delivery qty", fmt(object.delivery_qty, 0)],
        ["Revenue", fmt(object.revenue, 2)],
        ["Lines", fmt(object.lines, 0)],
        ["Arc width", fmt(object.arc_width, 2)],
      ];
    }

    return (
      <div
        style={{
          position: "absolute",
          left: x + 12,
          top: y + 12,
          background: "rgba(10, 14, 28, 0.92)",
          border: "1px solid rgba(255,255,255,0.15)",
          borderRadius: 12,
          padding: 10,
          maxWidth: 320,
          pointerEvents: "none",
          color: "rgba(255,255,255,0.92)",
          boxShadow: "0 12px 30px rgba(0,0,0,0.45)",
          fontSize: 12,
        }}
      >
        <div style={{ fontWeight: 800, marginBottom: 8 }}>{title}</div>
        <div style={{ display: "grid", gridTemplateColumns: "120px 1fr", gap: "6px 10px" }}>
          {rows.map(([k, v]) => (
            <React.Fragment key={k}>
              <div style={{ color: "rgba(255,255,255,0.65)" }}>{k}</div>
              <div style={{ color: "rgba(255,255,255,0.92)" }}>{v}</div>
            </React.Fragment>
          ))}
        </div>
      </div>
    );
  }

  // Optional: keep a pinned “selection panel”
  const pinned = selected?.object ? (
    <div className="card" style={{ marginTop: 14 }}>
      <div className="cardTitle">Selected</div>
      <pre style={{ margin: 0, whiteSpace: "pre-wrap", color: "rgba(255,255,255,0.82)" }}>
        {JSON.stringify(
          { layer: selected.layerId, ...selected.object },
          null,
          2
        )}
      </pre>
    </div>
  ) : null;

  return (
    <>
      <div className="headerRow">
        <div>
          <h2 style={{ margin: 0 }}>Flows Map</h2>
          <div className="pill">
            Hover for details • Click to pin • shops: <b>{payload.shop_nodes?.length ?? 0}</b> · suppliers:{" "}
            <b>{payload.supplier_nodes?.length ?? 0}</b> · flows: <b>{payload.flows?.length ?? 0}</b>
          </div>
        </div>
        <div className="row">
          <button className="button" onClick={run}>Refresh</button>
        </div>
      </div>

      {err ? <div className="err">{err}</div> : null}

      <div className="card">
        <div className="row">
          <input className="input" type="date" value={start} onChange={(e) => setStart(e.target.value)} />
          <input className="input" type="date" value={end} onChange={(e) => setEnd(e.target.value)} />
          <input className="input" type="number" min={10} max={500} value={topN} onChange={(e) => setTopN(Number(e.target.value))} />
          <button className="button" onClick={run}>Load Lanes</button>

          <button className="button secondary" onClick={() => setViewState((v) => ({ ...v, pitch: 0 }))}>Flat</button>
          <button className="button secondary" onClick={() => setViewState((v) => ({ ...v, pitch: 55 }))}>Tilt</button>
        </div>
        <div className="notice" style={{ marginTop: 8 }}>
          Suppliers (purple columns) show stock on order • Shops (green columns) show stock on hand • Arcs show demand flows.
        </div>
      </div>

      <div className="card" style={{ marginTop: 14, padding: 0, position: "relative" }}>
        <div style={{ height: "70vh", width: "100%", borderRadius: 18, overflow: "hidden" }}>
          <DeckGL
            viewState={viewState}
            controller={true}
            layers={layers}
            onViewStateChange={({ viewState }) => setViewState(viewState)}
          >
            <Map mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json" />
          </DeckGL>
        </div>

        {/* Hover tooltip */}
        {renderTooltip(hoverInfo)}
      </div>

      {pinned}
    </>
  );
}
