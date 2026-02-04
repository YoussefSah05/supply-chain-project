from __future__ import annotations

import math
import numpy as np
import pandas as pd

from src.webapp.backend.routes import forecast as forecast_routes


def test_sanitize_handles_nan_inf_and_timestamps():
    payload = {
        "a": float("nan"),
        "b": float("inf"),
        "c": -float("inf"),
        "d": np.float64(1.5),
        "e": pd.Timestamp("2024-01-01"),
        "f": [np.float32(2.0), pd.Timestamp("2024-02-01"), math.nan],
    }

    sanitized = forecast_routes._sanitize(payload)

    assert sanitized["a"] is None
    assert sanitized["b"] is None
    assert sanitized["c"] is None
    assert sanitized["d"] == 1.5
    assert sanitized["e"] == "2024-01-01T00:00:00"
    assert sanitized["f"][0] == 2.0
    assert sanitized["f"][1] == "2024-02-01T00:00:00"
    assert sanitized["f"][2] is None
