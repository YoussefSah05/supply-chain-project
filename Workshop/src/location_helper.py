import os
import json
import numpy as np
import pandas as pd


def load_locations() -> dict: # Load offline location data
    path = os.path.join(os.path.dirname(__file__), "web", "locations.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def week_start(d: pd.Timestamp) -> pd.Timestamp: # Normalise to week start (Monday)
    d = pd.Timestamp(d).normalize()
    return d - pd.Timedelta(days=int(d.weekday()))


def scale_height_m(stock_value: float, min_h=3000.0, max_h=120000.0) -> float:
    # Turn “stacks” into meters using log scale for good visuals
    h = np.log10(float(stock_value) + 1.0) * 25000.0
    return float(np.clip(h, min_h, max_h))
