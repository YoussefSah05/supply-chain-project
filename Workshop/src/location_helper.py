"""
location_helper.py

Helpers related to locations and UI scaling.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# Paths

# Workshop/src/location_helper.py -> Workshop is parent of src
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOCATIONS_PATH = PROJECT_ROOT / "web" / "locations.json"


# Public API

def load_locations(path: Path | str = DEFAULT_LOCATIONS_PATH) -> Any:
    """
    Load locations metadata from a JSON file.

    Args:
        path: Path to locations.json (defaults to workshop/web/locations.json)

    Returns:
        Parsed JSON content (dict or list, depending on file structure)

    Raises:
        FileNotFoundError: if the file does not exist
        json.JSONDecodeError: if the file is not valid JSON
    """
    p = Path(path)

    if not p.exists():
        raise FileNotFoundError(
            f"locations.json not found at: {p}\n"
            "Expected path: Workshop/web/locations.json"
        )

    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def week_start(date: pd.Timestamp | str) -> pd.Timestamp:
    """
    Normalize a date to the start of its week (Monday).

    Args:
        date: pandas Timestamp or date string

    Returns:
        pandas Timestamp normalized to Monday of the same week
    """
    d = pd.Timestamp(date).normalize()
    return d - pd.Timedelta(days=int(d.weekday()))


def scale_height_m(
    stock_value: float | None,
    *,
    multiplier: float = 25_000.0,
    min_h: float = 3_000.0,
    max_h: float = 120_000.0,
) -> float:
    """
    Scale a stock value into a visual height using logarithmic scaling.

    Args:
        stock_value: numeric stock value (may be None)
        multiplier: scaling factor applied to log value
        min_h: minimum height
        max_h: maximum height

    Returns:
        Scaled height as float, safe for UI usage.
    """
    # Handle None and invalid values
    try:
        v = float(stock_value) if stock_value is not None else 0.0
    except (TypeError, ValueError):
        v = 0.0

    if not np.isfinite(v):
        v = 0.0

    v = max(0.0, v)

    # Logarithmic scaling
    h = np.log10(v + 1.0) * multiplier

    return float(np.clip(h, min_h, max_h))
