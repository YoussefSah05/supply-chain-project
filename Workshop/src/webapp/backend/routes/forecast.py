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
    # helper used right before returning JSON (keeps FastAPI/JSON encoder happy)
    if obj is None:
        return None

    # numpy scalar -> plain python scalar
    if isinstance(obj, (np.floating, np.integer)):
        obj = obj.item()

    # floats: strip NaN/Inf because they aren't valid JSON
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj

    # pandas Timestamp / NaT -> ISO string / None
    if isinstance(obj, pd.Timestamp):
        if pd.isna(obj):
            return None
        return obj.isoformat()

    # dict: sanitize values recursively
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}

    # list/tuple: sanitize items recursively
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
    # run forecast on the currently active dataset bundle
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

    # empty history / unknown sku etc.
    if len(df) == 0:
        return []

    out = df.copy()

    # frontend expects a simple YYYY-MM-DD period string
    if "period" in out.columns:
        out["period"] = out["period"].astype("datetime64[ns]").dt.strftime("%Y-%m-%d")

    # convert dataframe to python objects, then make it JSON-safe
    records = out.to_dict(orient="records")

    return _sanitize(records)
