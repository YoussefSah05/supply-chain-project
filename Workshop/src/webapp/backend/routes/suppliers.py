from __future__ import annotations

from functools import lru_cache

from fastapi import APIRouter

from src.analysis_service import (
    analyze_supplier_performance,
    calculate_supplier_lead_times,
    get_supplier_ranking,
    get_supplier_risk_indicators,
)
from ..state import get_active_bundle, get_data_version

router = APIRouter()


@lru_cache(maxsize=8)
def _cached_performance(version: int):
    bundle = get_active_bundle()
    df = analyze_supplier_performance(bundle)
    return df.to_dict(orient="records")


@lru_cache(maxsize=8)
def _cached_lead_times(version: int):
    bundle = get_active_bundle()
    df = calculate_supplier_lead_times(bundle)
    return df.to_dict(orient="records")


@lru_cache(maxsize=8)
def _cached_ranking(version: int):
    bundle = get_active_bundle()
    df = get_supplier_ranking(bundle)
    return df.to_dict(orient="records")


@lru_cache(maxsize=8)
def _cached_risk(version: int):
    bundle = get_active_bundle()
    df = get_supplier_risk_indicators(bundle)
    return df.to_dict(orient="records")


@router.get("/performance")
def supplier_performance():
    """Get supplier performance metrics."""
    return _cached_performance(get_data_version())


@router.get("/lead-times")
def supplier_lead_times():
    """Get supplier lead time analysis."""
    return _cached_lead_times(get_data_version())


@router.get("/ranking")
def supplier_ranking():
    """Get comprehensive supplier ranking."""
    return _cached_ranking(get_data_version())


@router.get("/risk")
def supplier_risk():
    """Get supplier risk indicators."""
    return _cached_risk(get_data_version())


@router.get("/summary")
def supplier_summary():
    """Get summary statistics for suppliers."""
    version = get_data_version()
    perf = _cached_performance(version)
    ranking = _cached_ranking(version)
    risk = _cached_risk(version)

    total_suppliers = len(perf)
    total_revenue = sum(row.get("total_revenue", 0) for row in perf) if perf else 0.0

    risk_counts: dict[str, int] = {}
    for row in risk:
        level = row.get("risk_level")
        if level:
            risk_counts[level] = risk_counts.get(level, 0) + 1

    top_supplier = ranking[0] if ranking else None

    return {
        "total_suppliers": total_suppliers,
        "total_revenue": float(total_revenue),
        "risk_breakdown": risk_counts,
        "top_supplier": {
            "name": top_supplier.get("Supplier"),
            "revenue": float(top_supplier.get("total_revenue", 0.0)),
            "score": float(top_supplier.get("overall_score", 0.0)),
        } if top_supplier else None,
    }
