from __future__ import annotations

from fastapi import APIRouter
import pandas as pd
from src.analysis_service import compute_global_kpis, get_global_sales_time_series
from ..state import get_active_bundle

router = APIRouter()


@router.get("/global")
def global_kpis():
    bundle = get_active_bundle()
    k = compute_global_kpis(bundle)

    # JSON-safe datetimes
    for dt_key in ["date_min", "date_max"]:
        if k.get(dt_key) is not None:
            k[dt_key] = k[dt_key].isoformat()
    return k


@router.get("/sales-timeseries")
def sales_timeseries(freq: str = "W"):
    bundle = get_active_bundle()
    df = get_global_sales_time_series(bundle, freq=freq).copy()
    if len(df) == 0:
        return []

    df["period"] = df["period"].astype("datetime64[ns]").dt.strftime("%Y-%m-%d")
    return df.to_dict(orient="records")

@router.get("/date-range")
def date_range():
    bundle = get_active_bundle()
    orders = bundle.orders.copy()
    orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
    orders = orders.dropna(subset=["date"])
    if len(orders) == 0:
        return {"min": None, "max": None}
    return {
        "min": orders["date"].min().strftime("%Y-%m-%d"),
        "max": orders["date"].max().strftime("%Y-%m-%d"),
    }
