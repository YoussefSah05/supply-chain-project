from __future__ import annotations

from fastapi import APIRouter

from src.analysis_service import get_top_items_by_revenue
from ..state import get_active_bundle

router = APIRouter()


@router.get("/top-by-revenue")
def top_by_revenue(n: int = 10):
    bundle = get_active_bundle()
    df = get_top_items_by_revenue(bundle, n=n)
    return df.to_dict(orient="records")
