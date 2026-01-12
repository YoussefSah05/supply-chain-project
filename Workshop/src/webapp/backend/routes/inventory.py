from __future__ import annotations

from fastapi import APIRouter
import pandas as pd

from src.analysis_service import (
    compute_abc_analysis,
    calculate_days_of_inventory,
    get_inventory_optimization_recommendations,
)
from ..state import get_active_bundle

router = APIRouter()


@router.get("/abc-analysis")
def abc_analysis():
    """Get ABC analysis classification of SKUs."""
    bundle = get_active_bundle()
    df = compute_abc_analysis(bundle)
    return df.to_dict(orient="records")


@router.get("/days-of-inventory")
def days_of_inventory():
    """Get Days of Inventory (DOI) for all SKUs."""
    bundle = get_active_bundle()
    df = calculate_days_of_inventory(bundle)
    return df.to_dict(orient="records")


@router.get("/recommendations")
def inventory_recommendations(lead_time_days: int = 7, service_level: float = 0.95):
    """Get comprehensive inventory optimization recommendations."""
    bundle = get_active_bundle()
    df = get_inventory_optimization_recommendations(
        bundle,
        lead_time_days=lead_time_days,
        service_level=service_level,
    )
    return df.to_dict(orient="records")


@router.get("/summary")
def inventory_summary():
    """Get summary statistics for inventory optimization."""
    bundle = get_active_bundle()
    
    # ABC breakdown
    abc_df = compute_abc_analysis(bundle)
    abc_counts = abc_df["abc_class"].value_counts().to_dict()
    
    # DOI breakdown
    doi_df = calculate_days_of_inventory(bundle)
    status_counts = doi_df["status"].value_counts().to_dict()
    
    # Stock value
    sku_df = bundle.sku.copy()
    for col in ["StockOnHand", "BuyPrice"]:
        if col in sku_df.columns:
            sku_df[col] = pd.to_numeric(sku_df[col], errors="coerce").fillna(0.0)
    
    total_stock_value = (sku_df["StockOnHand"] * sku_df["BuyPrice"]).sum() if "BuyPrice" in sku_df.columns else 0.0
    total_units = sku_df["StockOnHand"].sum()
    
    # Low stock count
    low_stock_count = len(doi_df[doi_df["status"].isin(["Out of Stock", "Low Stock"])])
    
    return {
        "abc_breakdown": abc_counts,
        "status_breakdown": status_counts,
        "total_stock_value": float(total_stock_value),
        "total_units": float(total_units),
        "low_stock_count": low_stock_count,
        "total_skus": len(sku_df),
    }
