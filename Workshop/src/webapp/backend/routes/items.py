from __future__ import annotations

from fastapi import APIRouter

from src.analysis_service import get_top_items_by_revenue
from ..state import get_active_bundle

router = APIRouter()


@router.get("/top-by-revenue")
def top_by_revenue(n: int = 10):
    # compute top SKUs by revenue using the active dataset
    bundle = get_active_bundle()
    df = get_top_items_by_revenue(bundle, n=n)

    # return as plain records for the frontend
    return df.to_dict(orient="records")
