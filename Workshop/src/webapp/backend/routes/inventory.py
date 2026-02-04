from __future__ import annotations

from functools import lru_cache

from fastapi import APIRouter
import pandas as pd

from src.analysis_service import (
    compute_abc_analysis,
    calculate_days_of_inventory,
    compute_inventory_recommendation_base,
    build_inventory_recommendations_from_base,
)
from ..state import get_active_bundle, get_data_version

router = APIRouter()


@lru_cache(maxsize=8)
def _cached_abc_df(version: int):
    bundle = get_active_bundle()
    return compute_abc_analysis(bundle)


@lru_cache(maxsize=8)
def _cached_doi_df(version: int):
    bundle = get_active_bundle()
    return calculate_days_of_inventory(bundle)


@lru_cache(maxsize=16)
def _cached_recommendations(version: int, lead_time_days: int, service_level: float):
    base = _cached_recommendation_base(version)
    df = build_inventory_recommendations_from_base(
        base,
        lead_time_days=lead_time_days,
        service_level=service_level,
    )
    return df.to_dict(orient="records")


@lru_cache(maxsize=4)
def _cached_recommendation_base(version: int):
    bundle = get_active_bundle()
    return compute_inventory_recommendation_base(bundle)


@lru_cache(maxsize=8)
def _cached_summary(version: int):
    bundle = get_active_bundle()
    abc_df = _cached_abc_df(version)
    doi_df = _cached_doi_df(version)

    abc_counts = abc_df["abc_class"].value_counts().to_dict() if len(abc_df) > 0 else {}
    status_counts = doi_df["status"].value_counts().to_dict() if len(doi_df) > 0 else {}

    sku_df = bundle.sku.copy()
    for col in ["StockOnHand", "BuyPrice"]:
        if col in sku_df.columns:
            sku_df[col] = pd.to_numeric(sku_df[col], errors="coerce").fillna(0.0)

    total_stock_value = (sku_df["StockOnHand"] * sku_df["BuyPrice"]).sum() if "BuyPrice" in sku_df.columns else 0.0
    total_units = sku_df["StockOnHand"].sum()

    low_stock_count = len(doi_df[doi_df["status"].isin(["Out of Stock", "Low Stock"])])

    return {
        "abc_breakdown": abc_counts,
        "status_breakdown": status_counts,
        "total_stock_value": float(total_stock_value),
        "total_units": float(total_units),
        "low_stock_count": low_stock_count,
        "total_skus": len(sku_df),
    }


@router.get("/abc-analysis")
def abc_analysis():
    """Get ABC analysis classification of SKUs."""
    df = _cached_abc_df(get_data_version())
    return df.to_dict(orient="records")


@router.get("/days-of-inventory")
def days_of_inventory():
    """Get Days of Inventory (DOI) for all SKUs."""
    df = _cached_doi_df(get_data_version())
    return df.to_dict(orient="records")


@router.get("/recommendations")
def inventory_recommendations(lead_time_days: int = 7, service_level: float = 0.95):
    """Get comprehensive inventory optimization recommendations."""
    return _cached_recommendations(get_data_version(), lead_time_days, service_level)


@router.get("/summary")
def inventory_summary():
    """Get summary statistics for inventory optimization."""
    return _cached_summary(get_data_version())
