from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException

from ..state import get_active_bundle

router = APIRouter()


def _scale_height(v: float, min_h: float = 3000.0, max_h: float = 120000.0) -> float:
    """Simple log scaling for 3D column height (no helper dependency)."""
    # keep heights readable on the map (log scale + clamped range)
    v = float(v) if v is not None else 0.0
    if not np.isfinite(v) or v < 0:
        v = 0.0
    h = np.log10(v + 1.0) * 25000.0
    return float(np.clip(h, min_h, max_h))


@router.get("/lanes")
def flow_lanes(start: str, end: str, top_n: int = 80):
    """
    Returns nodes + arcs suitable for a 3D deck.gl map:
      - shop_nodes: [{id, lat, lon, height, stock}]
      - supplier_nodes: [{id, lat, lon, height, stock}]
      - flows: [{supplier, loc, delivery_qty, revenue, arc_width, src_lat, src_lon, dst_lat, dst_lon}]
    """
    bundle = get_active_bundle()

    # grab the active datasets (embedded or overrides)
    orders = bundle.orders.copy()
    sku = bundle.sku.copy()
    catalog = bundle.catalog.copy()

    # Parse and filter dates
    orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
    orders = orders.dropna(subset=["date"])

    # inclusive end date (end of day)
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
    orders = orders[(orders["date"] >= start_ts) & (orders["date"] <= end_ts)].copy()

    # nothing in range -> nothing to draw
    if len(orders) == 0:
        return {"shop_nodes": [], "supplier_nodes": [], "flows": []}

    # Load locations.json (shops + suppliers lat/lon)
    project_root = Path(__file__).resolve().parents[4]  # Workshop/
    loc_path = project_root / "web" / "locations.json"
    if not loc_path.exists():
        raise HTTPException(status_code=400, detail=f"Missing locations.json at: {loc_path}")

    loc = json.loads(loc_path.read_text(encoding="utf-8"))
    shops_map = loc.get("shops", {})
    suppliers_map = loc.get("suppliers", {})

    # Coerce numeric columns
    for col in ["DeliveryQty", "LokadNetAmount"]:
        if col in orders.columns:
            orders[col] = pd.to_numeric(orders[col], errors="coerce").fillna(0.0)

    for col in ["StockOnHand", "StockOnOrder"]:
        if col in sku.columns:
            sku[col] = pd.to_numeric(sku[col], errors="coerce").fillna(0.0)

    # Build nodes (stocks at shops)
    shop_stock = (
        sku.groupby("Loc", as_index=False)["StockOnHand"]
        .sum()
        .rename(columns={"StockOnHand": "stock"})
    )
    shop_stock["lat"] = shop_stock["Loc"].astype(str).map(lambda x: shops_map.get(x, {}).get("lat"))
    shop_stock["lon"] = shop_stock["Loc"].astype(str).map(lambda x: shops_map.get(x, {}).get("lon"))
    shop_nodes = shop_stock.dropna(subset=["lat", "lon"]).copy()
    shop_nodes["height"] = shop_nodes["stock"].map(_scale_height)
    shop_nodes = shop_nodes.rename(columns={"Loc": "id"})[["id", "lat", "lon", "stock", "height"]]

    # Build nodes (stock on order at suppliers)
    supplier_stock = (
        sku.groupby("Supplier", as_index=False)["StockOnOrder"]
        .sum()
        .rename(columns={"StockOnOrder": "stock"})
    )
    supplier_stock["lat"] = supplier_stock["Supplier"].astype(str).map(lambda x: suppliers_map.get(x, {}).get("lat"))
    supplier_stock["lon"] = supplier_stock["Supplier"].astype(str).map(lambda x: suppliers_map.get(x, {}).get("lon"))
    supplier_nodes = supplier_stock.dropna(subset=["lat", "lon"]).copy()
    supplier_nodes["height"] = supplier_nodes["stock"].map(_scale_height)
    supplier_nodes = supplier_nodes.rename(columns={"Supplier": "id"})[["id", "lat", "lon", "stock", "height"]]

    # Build flows (Supplier -> Loc) from orders + catalog mapping
    if "Supplier" not in catalog.columns:
        raise HTTPException(status_code=400, detail="Catalog.tsv must contain Supplier column.")

    flows = (
        orders.merge(catalog[["Ref", "Supplier"]], on="Ref", how="left")
        .dropna(subset=["Supplier", "Loc"])
        .groupby(["Supplier", "Loc"], as_index=False)
        .agg(
            delivery_qty=("DeliveryQty", "sum"),
            revenue=("LokadNetAmount", "sum"),
            lines=("OrderId", "count"),
        )
    )
    # add coords for arc endpoints
    flows["supplier"] = flows["Supplier"].astype(str)
    flows["shop"] = flows["Loc"].astype(str)
    flows["src_lat"] = flows["Supplier"].astype(str).map(lambda x: suppliers_map.get(x, {}).get("lat"))
    flows["src_lon"] = flows["Supplier"].astype(str).map(lambda x: suppliers_map.get(x, {}).get("lon"))
    flows["dst_lat"] = flows["Loc"].astype(str).map(lambda x: shops_map.get(x, {}).get("lat"))
    flows["dst_lon"] = flows["Loc"].astype(str).map(lambda x: shops_map.get(x, {}).get("lon"))
    flows = flows.dropna(subset=["src_lat", "src_lon", "dst_lat", "dst_lon"]).copy()

    # Arc width scaling (kept in a small range for visuals)
    flows["arc_width"] = np.clip(np.log1p(flows["delivery_qty"]), 1.0, 8.0)

    # keep only the strongest lanes to avoid overplotting
    flows = flows.sort_values("delivery_qty", ascending=False).head(int(top_n)).reset_index(drop=True)

    return {
        "shop_nodes": shop_nodes.to_dict(orient="records"),
        "supplier_nodes": supplier_nodes.to_dict(orient="records"),
        "flows": flows.to_dict(orient="records"),
    }
