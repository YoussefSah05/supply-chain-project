from __future__ import annotations

from fastapi import APIRouter
import pandas as pd

from src.analysis_service import (
    compute_stockout_kpis,
    get_stockout_time_series,
    get_top_stockout_skus,
    estimate_stockout_revenue_impact,
)
from ..state import get_active_bundle

router = APIRouter()


@router.get("/kpis")
def stockout_kpis():
    """Get stockout-related KPIs."""
    bundle = get_active_bundle()
    kpis = compute_stockout_kpis(bundle)
    return kpis


@router.get("/timeseries")
def stockout_timeseries(freq: str = "W"):
    """Get stockout time series aggregated by week or month."""
    bundle = get_active_bundle()
    df = get_stockout_time_series(bundle, freq=freq).copy()
    
    if len(df) == 0:
        return []
    
    # Convert period to string for JSON
    df["period"] = df["period"].astype("datetime64[ns]").dt.strftime("%Y-%m-%d")
    return df.to_dict(orient="records")


@router.get("/top-skus")
def top_stockout_skus(n: int = 10):
    """Get top SKUs by stockout frequency."""
    bundle = get_active_bundle()
    df = get_top_stockout_skus(bundle, n=n)
    return df.to_dict(orient="records")


@router.get("/revenue-impact")
def stockout_revenue_impact():
    """Estimate revenue impact of stockouts."""
    bundle = get_active_bundle()
    df = estimate_stockout_revenue_impact(bundle)
    return df.to_dict(orient="records")
