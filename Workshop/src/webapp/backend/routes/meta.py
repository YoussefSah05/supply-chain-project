from __future__ import annotations

from fastapi import APIRouter

from ..state import get_active_bundle

router = APIRouter()

@router.get("/skus")
def list_skus(limit: int = 5000):
    """
    Returns a sorted list of SKU strings for UI selection.
    """
    bundle = get_active_bundle()
    if bundle.sku is None or "SKU" not in bundle.sku.columns:
        return []
    skus = bundle.sku["SKU"].astype(str).dropna().unique().tolist()
    skus = sorted(skus)
    return skus[: int(limit)]
