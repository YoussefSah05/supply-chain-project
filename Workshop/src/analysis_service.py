"""
analysis_service.py

Deterministic computations on a DataBundle.

Design goals:
- Explicit precondition checks (raise ValueError for invalid arguments).
- Small helpers to keep code readable and testable.
"""

from __future__ import annotations

import pandas as pd

from src.data_loader import DataBundle



# Internal helpers

_ALLOWED_FREQ = {"W", "M"}  # weekly / monthly


def _validate_freq(freq: str) -> None:
    """Validate frequency argument."""
    if freq not in _ALLOWED_FREQ:
        raise ValueError(f"Invalid freq '{freq}'. Allowed: {sorted(_ALLOWED_FREQ)}")


def _prepare_orders(orders: pd.DataFrame) -> pd.DataFrame:
    """
    Clean orders dataframe:
    - Parse 'date' as datetime; drop invalid dates.
    - Coerce numeric columns; missing/invalid -> 0.
    - Return a *copy* so we don't mutate input.

    Expected columns (at least): date, DeliveryQty, LokadNetAmount, OrderId, Ref
    """
    df = orders.copy()

    # Parse dates
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    # Coerce numerics
    for col in ["DeliveryQty", "LokadNetAmount"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    return df


def _period_from_dates(dates: pd.Series, freq: str) -> pd.Series:
    """
    Convert a datetime series to a period label series.
    We use a normalized timestamp at period start for easy sorting/plotting.
    """
    if freq == "W":
        # start of ISO week (Monday). Using pandas Period can be awkward for plots.
        return dates.dt.to_period("W").dt.start_time
    if freq == "M":
        return dates.dt.to_period("M").dt.start_time
    raise ValueError("freq validated elsewhere")  # defensive



# Public API

def compute_global_kpis(bundle: DataBundle) -> dict:
    """
    Compute global KPIs from the bundle.

    Returns a dict so it is easy to display in UI and easy to test.
    """
    orders = _prepare_orders(bundle.orders)

    total_revenue = float(orders["LokadNetAmount"].sum()) if "LokadNetAmount" in orders.columns else 0.0
    total_units = float(orders["DeliveryQty"].sum()) if "DeliveryQty" in orders.columns else 0.0
    nb_orders = int(orders["OrderId"].nunique()) if "OrderId" in orders.columns else 0

    date_min = orders["date"].min() if len(orders) else None
    date_max = orders["date"].max() if len(orders) else None

    return {
        "total_revenue": total_revenue,
        "total_units_sold": total_units,
        "nb_orders": nb_orders,
        "nb_items": int(bundle.catalog["Ref"].nunique()) if "Ref" in bundle.catalog.columns else 0,
        "nb_skus": int(bundle.sku["SKU"].nunique()) if "SKU" in bundle.sku.columns else 0,
        "date_min": date_min,
        "date_max": date_max,
    }


def get_global_sales_time_series(bundle: DataBundle, freq: str = "W") -> pd.DataFrame:
    """
    Aggregate sales over time (weekly or monthly).

    Output columns:
      - period: Timestamp (start of week/month)
      - total_units
      - total_revenue
    """
    # tests freq validation
    _validate_freq(freq)

    orders = _prepare_orders(bundle.orders)

    if len(orders) == 0:
        return pd.DataFrame(columns=["period", "total_units", "total_revenue"])

    orders["period"] = _period_from_dates(orders["date"], freq)

    grouped = (
        orders.groupby("period", as_index=False)
        .agg(total_units=("DeliveryQty", "sum"), total_revenue=("LokadNetAmount", "sum"))
        .sort_values("period")
        .reset_index(drop=True)
    )
    return grouped


def get_top_items_by_revenue(bundle: DataBundle, n: int = 10) -> pd.DataFrame:
    """
    Top items (Ref) by total revenue.

    Output columns (stable order for UI/tests):
      Ref, Category, Brand, Supplier, total_units, total_revenue
    """
    if n <= 0:
        return pd.DataFrame(columns=["Ref", "Category", "Brand", "Supplier", "total_units", "total_revenue"])

    orders = _prepare_orders(bundle.orders)
    if len(orders) == 0:
        return pd.DataFrame(columns=["Ref", "Category", "Brand", "Supplier", "total_units", "total_revenue"])

    # Aggregate per Ref
    agg = (
        orders.groupby("Ref", as_index=False)
        .agg(total_units=("DeliveryQty", "sum"), total_revenue=("LokadNetAmount", "sum"))
    )

    # Join catalog metadata if present
    cat_cols = [c for c in ["Ref", "Category", "Brand", "Supplier"] if c in bundle.catalog.columns]
    catalog_meta = bundle.catalog[cat_cols].drop_duplicates("Ref") if "Ref" in cat_cols else pd.DataFrame(columns=cat_cols)

    out = agg.merge(catalog_meta, on="Ref", how="left")

    # Ensure required output columns exist
    for c in ["Category", "Brand", "Supplier"]:
        if c not in out.columns:
            out[c] = None

    out = out[["Ref", "Category", "Brand", "Supplier", "total_units", "total_revenue"]]
    out = out.sort_values("total_revenue", ascending=False).head(n).reset_index(drop=True)
    return out
