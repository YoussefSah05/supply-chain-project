"""
forecast_service.py

Forecast layer:
- Extract a SKU weekly/monthly time series from DataBundle orders
- Produce point forecasts using:
    - exponential smoothing
    - Optional simple seasonal decomposition (multiplicative pattern)
- Produce probabilistic forecasts via Monte Carlo sampling:
    - mean + percentiles p10..p90
    - sample_0..sample_k columns for visualization (bounded)

Design goals:
- Deterministic and reproducible (random_state).
- Clear preconditions (raise ValueError early).
- Output schema stable for UI/tests.
"""

from __future__ import annotations

from typing import Optional, Tuple, Union

import numpy as np
import pandas as pd

from src.data_loader import DataBundle
from src.analysis_service import _prepare_orders


# Validation helpers

_ALLOWED_FREQ = {"W", "M"}


def _validate_freq(freq: str) -> None:
    """Only allow weekly or monthly aggregation."""
    if freq not in _ALLOWED_FREQ:
        raise ValueError(f"freq must be 'W' (week) or 'M' (month). Got '{freq}'.")


def _validate_positive_int(name: str, value: int) -> None:
    """Validate that value is a positive integer."""
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive int (got {value}).")


def _period_start(dates: pd.Series, freq: str) -> pd.Series:
    """Convert datetime series into period-start timestamps (week/month)."""
    return dates.dt.to_period(freq).dt.start_time


def _future_periods(last_period: pd.Timestamp, horizon: int, freq: str) -> pd.DatetimeIndex:
    """
    Generate horizon future periods strictly after last_period.

    Weekly  -> W-MON (week starts Monday)
    Monthly -> MS (month start)
    """
    pd_freq = "W-MON" if freq == "W" else "MS"
    return pd.date_range(start=last_period, periods=horizon + 1, freq=pd_freq)[1:]


# Public API

def get_sku_time_series(data: DataBundle, sku: str, freq: str = "W") -> pd.DataFrame:
    """
    Retrieve weekly/monthly aggregated time series for a given SKU.

    Returns a DataFrame with columns:
      - period (Timestamp)
      - total_units
      - total_revenue

    Raises:
      ValueError if freq is not 'W' or 'M'
    """
    _validate_freq(freq)

    orders = _prepare_orders(data.orders)

    if "SKU" not in orders.columns:
        return pd.DataFrame(columns=["period", "total_units", "total_revenue"])

    # string compare to avoid dtype mismatches
    orders_sku = orders[orders["SKU"].astype(str) == str(sku)].copy()

    if len(orders_sku) == 0:
        return pd.DataFrame(columns=["period", "total_units", "total_revenue"])

    orders_sku["period"] = _period_start(orders_sku["date"], freq)

    grouped = (
        orders_sku.groupby("period", as_index=False)
        .agg(
            total_units=("DeliveryQty", "sum"),
            total_revenue=("LokadNetAmount", "sum"),
        )
        .sort_values("period")
        .reset_index(drop=True)
    )
    return grouped


def exponential_smoothing_forecast(
    ts: pd.Series,
    horizon: int,
    alpha: float = 0.3,
    beta: float = 0.1,
) -> Tuple[np.ndarray, float]:
    """
    Exponential Smoothing.

    Args:
        ts: time series (e.g., total_units by period)
        horizon: number of future points to predict
        alpha: level smoothing factor in [0,1]
        beta: trend smoothing factor in [0,1]

    Returns:
        predictions: np.ndarray length = horizon (non-negative)
        std_error: float >= 0, estimated std of one-step residuals

    Edge cases:
      - <2 valid points: constant forecast at mean (or 0), std_error = 0
    """
    _validate_positive_int("horizon", horizon)

    ts_clean = pd.to_numeric(ts, errors="coerce").dropna().astype(float)

    if len(ts_clean) < 2:
        mean_val = float(ts_clean.mean()) if len(ts_clean) > 0 else 0.0
        return np.full(horizon, max(0.0, mean_val), dtype=float), 0.0

    values = ts_clean.to_numpy()

    # Initialization
    level = values[0]
    trend = values[1] - values[0]

    errors: list[float] = []

    # Fit on history
    for i in range(1, len(values)):
        last_level = level
        last_trend = trend

        # One-step ahead prediction
        predicted = last_level + last_trend
        errors.append(values[i] - predicted)

        # Update
        level = alpha * values[i] + (1 - alpha) * (last_level + last_trend)
        trend = beta * (level - last_level) + (1 - beta) * last_trend

    std_error = float(np.std(errors, ddof=0)) if errors else 0.0

    # Future predictions
    predictions = np.array([level + (h + 1) * trend for h in range(horizon)], dtype=float)
    predictions = np.maximum(0.0, predictions)  # no negative demand
    return predictions, std_error


def seasonal_decomposition_forecast(
    ts: pd.Series,
    horizon: int,
    period: int = 4,
) -> Tuple[np.ndarray, float]:
    """
    Simple seasonal decomposition forecast (multiplicative seasonality).

    Steps:
      1) Estimate seasonal pattern as mean value at each cycle position.
      2) Normalize pattern to mean 1.0.
      3) Deseasonalize series by dividing by seasonal factor.
      4) Forecast deseasonalized series using Holt smoothing.
      5) Reseasonalize forecast by multiplying by seasonal factors.

    Fallback:
      If not enough data (len < 2*period), uses exponential_smoothing_forecast.
    """
    _validate_positive_int("horizon", horizon)
    _validate_positive_int("period", period)

    s = pd.to_numeric(ts, errors="coerce").dropna().astype(float)
    if len(s) < period * 2:
        return exponential_smoothing_forecast(s, horizon)

    values = s.to_numpy()
    n = len(values)

    seasonal = np.zeros(period, dtype=float)
    counts = np.zeros(period, dtype=int)

    for i, v in enumerate(values):
        k = i % period
        seasonal[k] += v
        counts[k] += 1

    for k in range(period):
        seasonal[k] = seasonal[k] / counts[k] if counts[k] > 0 else 1.0

    mean_season = float(np.mean(seasonal)) if np.mean(seasonal) != 0 else 1.0
    seasonal = seasonal / mean_season  # normalize mean to 1

    deseasonalized = np.array([values[i] / seasonal[i % period] for i in range(n)], dtype=float)
    deseasonalized_series = pd.Series(deseasonalized, index=s.index)

    trend_forecast, std_error = exponential_smoothing_forecast(deseasonalized_series, horizon)

    predictions = np.array(
        [trend_forecast[h] * seasonal[(n + h) % period] for h in range(horizon)],
        dtype=float,
    )
    predictions = np.maximum(0.0, predictions)
    return predictions, std_error


def probabilistic_forecast(
    data: DataBundle,
    sku: str,
    horizon: int = 4,
    freq: str = "W",
    n_samples: int = 1000,
    use_seasonal: bool = True,
    random_state: Optional[Union[int, np.random.Generator]] = None,
) -> pd.DataFrame:
    """
    Generate a probabilistic forecast (Monte Carlo) for a given SKU.

    Output columns (always):
      period, kind, mean, p10, p25, p50, p75, p90

    Adds:
      sample_0..sample_k (k<=100) for visualization.

    Behavior:
      - If no history -> returns empty dataframe with standard columns.
      - Forecast uses total_units (demand).
      - Uncertainty grows with horizon as std * sqrt(h).
      - Negative samples are clipped to 0.

    random_state:
      - int seed OR numpy Generator OR None
    """
    _validate_freq(freq)
    _validate_positive_int("horizon", horizon)
    _validate_positive_int("n_samples", n_samples)

    # RNG setup
    if isinstance(random_state, np.random.Generator):
        rng = random_state
    else:
        rng = np.random.default_rng(random_state)

    hist = get_sku_time_series(data, sku, freq=freq)

    base_cols = ["period", "kind", "mean", "p10", "p25", "p50", "p75", "p90"]
    if len(hist) == 0:
        return pd.DataFrame(columns=base_cols)

    ts = hist.set_index("period")["total_units"]

    # Choose method
    if use_seasonal and len(ts.dropna()) >= 8:
        season_len = 4 if freq == "W" else 12
        preds, std_error = seasonal_decomposition_forecast(ts, horizon, period=season_len)
    else:
        preds, std_error = exponential_smoothing_forecast(ts, horizon)

    # Uncertainty grows with horizon
    std_errors = std_error * np.sqrt(np.arange(1, horizon + 1, dtype=float))

    # Samples: shape (horizon, n_samples)
    samples = np.zeros((horizon, n_samples), dtype=float)
    for h in range(horizon):
        samples[h, :] = rng.normal(loc=preds[h], scale=std_errors[h], size=n_samples)

    samples = np.maximum(0.0, samples)

    last_period = pd.Timestamp(hist["period"].max())
    future_periods = _future_periods(last_period, horizon=horizon, freq=freq)

    forecast_df = pd.DataFrame(
        {
            "period": future_periods,
            "kind": "forecast",
            "mean": preds,
            "p10": np.percentile(samples, 10, axis=1),
            "p25": np.percentile(samples, 25, axis=1),
            "p50": np.percentile(samples, 50, axis=1),
            "p75": np.percentile(samples, 75, axis=1),
            "p90": np.percentile(samples, 90, axis=1),
        }
    )

    # Add sample columns for visualization (bounded)
    k = min(100, n_samples)
    sample_cols = [f"sample_{i}" for i in range(k)]
    samples_df = pd.DataFrame(samples[:, :k], columns=sample_cols)
    forecast_df = pd.concat([forecast_df, samples_df], axis=1)

    # Historical block (base columns)
    hist_df = hist[["period", "total_units"]].copy()
    hist_df = hist_df.rename(columns={"total_units": "mean"})
    hist_df["kind"] = "historical"

    # Build ALL missing columns at once
    missing_cols = [c for c in forecast_df.columns if c not in hist_df.columns]

    if missing_cols:
        nan_block = pd.DataFrame(
            np.nan,
            index=hist_df.index,
            columns=missing_cols,
        )
        hist_df = pd.concat([hist_df, nan_block], axis=1)

    # Reorder columns exactly like forecast_df
    hist_df = hist_df[forecast_df.columns]


    # Combine
    result = pd.concat([hist_df, forecast_df], ignore_index=True)
    result = result.sort_values("period").reset_index(drop=True)
    return result


def get_sku_forecast(data: DataBundle, sku: str, horizon: int = 4, freq: str = "W") -> pd.DataFrame:
    """
    Compatibility wrapper (keeps the old API name).
    """
    return probabilistic_forecast(data, sku, horizon=horizon, freq=freq)
