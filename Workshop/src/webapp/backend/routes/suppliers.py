from __future__ import annotations

from fastapi import APIRouter
import pandas as pd

from src.analysis_service import (
    analyze_supplier_performance,
    calculate_supplier_lead_times,
    get_supplier_ranking,
    get_supplier_risk_indicators,
)
from ..state import get_active_bundle

router = APIRouter()


@router.get("/performance")
def supplier_performance():
    """Get supplier performance metrics."""
    bundle = get_active_bundle()
    df = analyze_supplier_performance(bundle)
    return df.to_dict(orient="records")


@router.get("/lead-times")
def supplier_lead_times():
    """Get supplier lead time analysis."""
    bundle = get_active_bundle()
    df = calculate_supplier_lead_times(bundle)
    return df.to_dict(orient="records")


@router.get("/ranking")
def supplier_ranking():
    """Get comprehensive supplier ranking."""
    bundle = get_active_bundle()
    df = get_supplier_ranking(bundle)
    return df.to_dict(orient="records")


@router.get("/risk")
def supplier_risk():
    """Get supplier risk indicators."""
    bundle = get_active_bundle()
    df = get_supplier_risk_indicators(bundle)
    return df.to_dict(orient="records")


@router.get("/summary")
def supplier_summary():
    """Get summary statistics for suppliers."""
    bundle = get_active_bundle()
    
    perf_df = analyze_supplier_performance(bundle)
    ranking_df = get_supplier_ranking(bundle)
    risk_df = get_supplier_risk_indicators(bundle)
    
    total_suppliers = len(perf_df)
    total_revenue = perf_df["total_revenue"].sum() if len(perf_df) > 0 else 0.0
    
    # Risk breakdown
    risk_counts = risk_df["risk_level"].value_counts().to_dict() if len(risk_df) > 0 else {}
    
    # Top supplier
    top_supplier = ranking_df.iloc[0] if len(ranking_df) > 0 else None
    
    return {
        "total_suppliers": total_suppliers,
        "total_revenue": float(total_revenue),
        "risk_breakdown": risk_counts,
        "top_supplier": {
            "name": top_supplier["Supplier"] if top_supplier is not None else None,
            "revenue": float(top_supplier["total_revenue"]) if top_supplier is not None else 0.0,
            "score": float(top_supplier["overall_score"]) if top_supplier is not None else 0.0,
        } if top_supplier is not None else None,
    }
