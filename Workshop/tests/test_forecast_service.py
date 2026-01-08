"""
Tests for src/forecast_service.py

Covers:
- get_sku_time_series structure & invalid freq
- forecast functions boundary behavior
- probabilistic_forecast invariants
- regression: returned frame includes sample_0..sample_99

Technique: assertions + boundary + reproducible randomness.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import forecast_service


def test_get_sku_time_series_invalid_freq_raises(databundle):
    sku = databundle.orders.iloc[0]["SKU"]
    with pytest.raises(ValueError):
        forecast_service.get_sku_time_series(databundle, sku=sku, freq="D")


def test_get_sku_time_series_empty_for_missing_sku(databundle):
    ts = forecast_service.get_sku_time_series(databundle, sku="SKU_DOES_NOT_EXIST", freq="W")
    assert list(ts.columns) == ["period", "total_units", "total_revenue"]
    assert len(ts) == 0


def test_exponential_smoothing_forecast_small_series():
    preds0, std0 = forecast_service.exponential_smoothing_forecast(pd.Series([], dtype=float), horizon=4)
    assert len(preds0) == 4
    assert std0 == 0.0

    preds1, std1 = forecast_service.exponential_smoothing_forecast(pd.Series([5.0]), horizon=3)
    assert len(preds1) == 3
    assert np.allclose(preds1, 5.0)
    assert std1 == 0.0


def test_seasonal_decomposition_fallback_when_too_short():
    ts = pd.Series([1, 2, 3, 4, 5], dtype=float)
    preds, std = forecast_service.seasonal_decomposition_forecast(ts, horizon=4, period=4)
    assert len(preds) == 4
    assert std >= 0.0
    assert (preds >= 0).all()


def test_probabilistic_forecast_schema_and_invariants(databundle):
    sku = databundle.orders.iloc[0]["SKU"]

    result = forecast_service.probabilistic_forecast(
        databundle,
        sku=sku,
        horizon=4,
        freq="W",
        n_samples=200,
        random_state=123,
        use_seasonal=False,
    )

    for c in ["period", "kind", "mean", "p10", "p25", "p50", "p75", "p90"]:
        assert c in result.columns

    assert "historical" in set(result["kind"])
    assert "forecast" in set(result["kind"])
    assert result["period"].is_monotonic_increasing

    forecast_part = result[result["kind"] == "forecast"]
    assert len(forecast_part) == 4

    assert (forecast_part["p10"] <= forecast_part["p25"]).all()
    assert (forecast_part["p25"] <= forecast_part["p50"]).all()
    assert (forecast_part["p50"] <= forecast_part["p75"]).all()
    assert (forecast_part["p75"] <= forecast_part["p90"]).all()

    assert (forecast_part[["mean", "p10", "p90"]] >= 0).all().all()


def test_probabilistic_forecast_includes_sample_columns(databundle):
    """
    Ensures sample_0..sample_99 exist.
    """
    sku = databundle.orders.iloc[0]["SKU"]

    result = forecast_service.probabilistic_forecast(
        databundle,
        sku=sku,
        horizon=3,
        freq="W",
        n_samples=150,
        random_state=0,
    )

    for i in range(100):
        assert f"sample_{i}" in result.columns
