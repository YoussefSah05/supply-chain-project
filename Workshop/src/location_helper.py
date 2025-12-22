import os
import json
import numpy as np
import pandas as pd


def load_locations() -> dict:
    base_dir = os.path.dirname(os.path.dirname(__file__))  # project root
    path = os.path.join(base_dir, "web", "locations.json")

    if not os.path.exists(path):
        raise FileNotFoundError(
            f"locations.json not found at: {path}\n"
            "Expected path: Workshop/web/locations.json"
        )

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def week_start(d: pd.Timestamp) -> pd.Timestamp: # Normalise to week start (Monday)
    d = pd.Timestamp(d).normalize()
    return d - pd.Timedelta(days=int(d.weekday()))


def scale_height_m(
    stock_value: float,
    *,
    multiplier: float = 25000.0,
    min_h: float = 3000.0,
    max_h: float = 120000.0,
) -> float:
    if stock_value is None:
        stock_value = 0.0

    v = float(stock_value)
    if not np.isfinite(v):
        v = 0.0

    v = max(0.0, v)
    h = np.log10(v + 1.0) * multiplier
    return float(np.clip(h, min_h, max_h))
