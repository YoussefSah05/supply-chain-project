from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from fastapi import APIRouter

from src.forecast_service import probabilistic_forecast
from ..state import get_active_bundle

router = APIRouter()


def _sanitize(obj: Any) -> Any:
    """
    Recursively convert values to JSON-safe types:
    - NaN / +inf / -inf -> None
    - numpy floats -> python float
    - pandas timestamps -> ISO strings
    """
    # None stays None
    if obj is None:
        return None

    # numpy scalar -> python scalar
    if isinstance(obj, (np.floating, np.integer)):
        obj = obj.item()

    # floats: remove NaN/Inf
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj

    # pandas Timestamp / NaT
    if isinstance(obj, pd.Timestamp):
        if pd.isna(obj):
            return None
        return obj.isoformat()

    # dict
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}

    # list/tuple
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]

    return obj


@router.get("/sku")
def forecast_sku(
    sku: str,
    horizon: int = 4,
    freq: str = "W",
    n_samples: int = 500,
    use_seasonal: bool = True,
    seed: int = 0,
):
    bundle = get_active_bundle()

    df = probabilistic_forecast(
        bundle,
        sku=sku,
        horizon=horizon,
        freq=freq,
        n_samples=n_samples,
        use_seasonal=use_seasonal,
        random_state=seed,
    )

    if len(df) == 0:
        return []

    out = df.copy()

    if "period" in out.columns:
        out["period"] = out["period"].astype("datetime64[ns]").dt.strftime("%Y-%m-%d")

    # Convert to python objects first
    records = out.to_dict(orient="records")

    return _sanitize(records)
