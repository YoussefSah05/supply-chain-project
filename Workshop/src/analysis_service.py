"""
analysis_service.py

Deterministic computations on a DataBundle.

Design goals:
- Explicit precondition checks (raise ValueError for invalid arguments).
- Small helpers to keep code readable and testable.
"""

from __future__ import annotations

import numpy as np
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


# Stockout Analysis Functions

def _prepare_stockouts(stockouts: pd.DataFrame) -> pd.DataFrame:
    """
    Clean stockouts dataframe:
    - Parse 'date' as datetime; drop invalid dates.
    - Convert StockOut to boolean.
    - Return a *copy* so we don't mutate input.
    """
    df = stockouts.copy()
    
    # Parse dates
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    
    # Convert StockOut to boolean (handle string "true"/"false" and actual booleans)
    if "StockOut" in df.columns:
        df["StockOut"] = df["StockOut"].astype(str).str.lower().isin(["true", "1", "yes"])
    
    return df


def compute_stockout_kpis(bundle: DataBundle) -> dict:
    """
    Compute stockout-related KPIs.
    
    Returns:
        - total_stockout_days: Total number of stockout days across all SKUs
        - unique_skus_with_stockouts: Number of unique SKUs that experienced stockouts
        - avg_stockout_duration: Average duration of stockout periods (in days)
        - max_stockout_duration: Maximum stockout duration for any SKU
        - stockout_frequency: Number of distinct stockout events
    """
    stockouts = _prepare_stockouts(bundle.stockouts)
    
    if len(stockouts) == 0:
        return {
            "total_stockout_days": 0,
            "unique_skus_with_stockouts": 0,
            "avg_stockout_duration": 0.0,
            "max_stockout_duration": 0,
            "stockout_frequency": 0,
        }
    
    # Filter to only stockout days
    stockout_days = stockouts[stockouts["StockOut"] == True].copy()
    
    if len(stockout_days) == 0:
        return {
            "total_stockout_days": 0,
            "unique_skus_with_stockouts": 0,
            "avg_stockout_duration": 0.0,
            "max_stockout_duration": 0,
            "stockout_frequency": 0,
        }
    
    total_stockout_days = len(stockout_days)
    unique_skus = stockout_days["SKU"].nunique()
    
    # Calculate stockout periods (consecutive days)
    stockout_days = stockout_days.sort_values(["SKU", "date"])
    stockout_days["prev_date"] = stockout_days.groupby("SKU")["date"].shift(1)
    stockout_days["days_since_last"] = (stockout_days["date"] - stockout_days["prev_date"]).dt.days
    
    # Mark start of new periods (gap > 1 day or first occurrence)
    stockout_days["period_start"] = (stockout_days["days_since_last"].isna()) | (stockout_days["days_since_last"] > 1)
    stockout_days["period_id"] = stockout_days.groupby("SKU")["period_start"].cumsum()
    
    # Calculate duration of each period
    period_durations = (
        stockout_days.groupby(["SKU", "period_id"], as_index=False)
        .agg(period_start=("date", "min"), period_end=("date", "max"))
    )
    period_durations["duration"] = (period_durations["period_end"] - period_durations["period_start"]).dt.days + 1
    
    avg_duration = float(period_durations["duration"].mean()) if len(period_durations) > 0 else 0.0
    max_duration = int(period_durations["duration"].max()) if len(period_durations) > 0 else 0
    frequency = len(period_durations)
    
    return {
        "total_stockout_days": total_stockout_days,
        "unique_skus_with_stockouts": unique_skus,
        "avg_stockout_duration": avg_duration,
        "max_stockout_duration": max_duration,
        "stockout_frequency": frequency,
    }


def get_stockout_time_series(bundle: DataBundle, freq: str = "W") -> pd.DataFrame:
    """
    Aggregate stockouts over time (weekly or monthly).
    
    Output columns:
      - period: Timestamp (start of week/month)
      - stockout_days: Number of stockout days in period
      - unique_skus: Number of unique SKUs with stockouts in period
      - stockout_rate: Percentage of days with stockouts (if daily data available)
    """
    _validate_freq(freq)
    
    stockouts = _prepare_stockouts(bundle.stockouts)
    
    if len(stockouts) == 0:
        return pd.DataFrame(columns=["period", "stockout_days", "unique_skus", "stockout_rate"])
    
    # Filter to stockout days only
    stockout_days = stockouts[stockouts["StockOut"] == True].copy()
    
    if len(stockout_days) == 0:
        return pd.DataFrame(columns=["period", "stockout_days", "unique_skus", "stockout_rate"])
    
    stockout_days["period"] = _period_from_dates(stockout_days["date"], freq)
    
    grouped = (
        stockout_days.groupby("period", as_index=False)
        .agg(
            stockout_days=("date", "count"),
            unique_skus=("SKU", "nunique")
        )
    )
    
    # Calculate stockout rate (approximate - assumes daily data)
    # Count total unique dates per period for rate calculation
    all_dates = stockouts.copy()
    all_dates["period"] = _period_from_dates(all_dates["date"], freq)
    period_totals = all_dates.groupby("period")["date"].nunique().reset_index()
    period_totals.columns = ["period", "total_days"]
    
    grouped = grouped.merge(period_totals, on="period", how="left")
    grouped["stockout_rate"] = (grouped["stockout_days"] / grouped["total_days"] * 100).fillna(0.0)
    grouped = grouped.drop(columns=["total_days"])
    
    grouped = grouped.sort_values("period").reset_index(drop=True)
    return grouped


def get_top_stockout_skus(bundle: DataBundle, n: int = 10) -> pd.DataFrame:
    """
    Top SKUs by stockout frequency/duration.
    
    Output columns:
      SKU, Ref, Brand, Loc, stockout_days, stockout_periods, avg_duration, max_duration
    """
    if n <= 0:
        return pd.DataFrame(columns=["SKU", "Ref", "Brand", "Loc", "stockout_days", "stockout_periods", "avg_duration", "max_duration"])
    
    stockouts = _prepare_stockouts(bundle.stockouts)
    
    if len(stockouts) == 0:
        return pd.DataFrame(columns=["SKU", "Ref", "Brand", "Loc", "stockout_days", "stockout_periods", "avg_duration", "max_duration"])
    
    stockout_days = stockouts[stockouts["StockOut"] == True].copy()
    
    if len(stockout_days) == 0:
        return pd.DataFrame(columns=["SKU", "Ref", "Brand", "Loc", "stockout_days", "stockout_periods", "avg_duration", "max_duration"])
    
    # Aggregate by SKU
    sku_agg = (
        stockout_days.groupby("SKU", as_index=False)
        .agg(stockout_days=("date", "count"))
    )
    
    # Calculate periods per SKU
    stockout_days = stockout_days.sort_values(["SKU", "date"])
    stockout_days["prev_date"] = stockout_days.groupby("SKU")["date"].shift(1)
    stockout_days["days_since_last"] = (stockout_days["date"] - stockout_days["prev_date"]).dt.days
    stockout_days["period_start"] = (stockout_days["days_since_last"].isna()) | (stockout_days["days_since_last"] > 1)
    stockout_days["period_id"] = stockout_days.groupby("SKU")["period_start"].cumsum()
    
    period_stats = (
        stockout_days.groupby(["SKU", "period_id"], as_index=False)
        .agg(period_start=("date", "min"), period_end=("date", "max"))
    )
    period_stats["duration"] = (period_stats["period_end"] - period_stats["period_start"]).dt.days + 1
    
    period_summary = (
        period_stats.groupby("SKU", as_index=False)
        .agg(
            stockout_periods=("period_id", "count"),
            avg_duration=("duration", "mean"),
            max_duration=("duration", "max")
        )
    )
    
    sku_agg = sku_agg.merge(period_summary, on="SKU", how="left")
    
    # Join SKU metadata
    sku_cols = [c for c in ["SKU", "Ref", "Brand", "Loc"] if c in bundle.sku.columns]
    sku_meta = bundle.sku[sku_cols].drop_duplicates("SKU") if "SKU" in sku_cols else pd.DataFrame(columns=sku_cols)
    
    out = sku_agg.merge(sku_meta, on="SKU", how="left")
    
    # Ensure required columns exist
    for c in ["Ref", "Brand", "Loc"]:
        if c not in out.columns:
            out[c] = None
    
    out = out[["SKU", "Ref", "Brand", "Loc", "stockout_days", "stockout_periods", "avg_duration", "max_duration"]]
    out = out.sort_values("stockout_days", ascending=False).head(n).reset_index(drop=True)
    
    # Round durations
    out["avg_duration"] = out["avg_duration"].round(1)
    out["max_duration"] = out["max_duration"].astype(int)
    
    return out


def estimate_stockout_revenue_impact(bundle: DataBundle) -> pd.DataFrame:
    """
    Estimate lost revenue due to stockouts by correlating stockout periods with sales drops.
    
    Output columns:
      SKU, Ref, Brand, Loc, stockout_days, avg_daily_revenue, estimated_lost_revenue
    """
    stockouts = _prepare_stockouts(bundle.stockouts)
    orders = _prepare_orders(bundle.orders)
    
    if len(stockouts) == 0 or len(orders) == 0:
        return pd.DataFrame(columns=["SKU", "Ref", "Brand", "Loc", "stockout_days", "avg_daily_revenue", "estimated_lost_revenue"])
    
    # Get stockout days per SKU
    stockout_days = stockouts[stockouts["StockOut"] == True].copy()
    
    if len(stockout_days) == 0:
        return pd.DataFrame(columns=["SKU", "Ref", "Brand", "Loc", "stockout_days", "avg_daily_revenue", "estimated_lost_revenue"])
    
    # Calculate average daily revenue per SKU (on non-stockout days)
    orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
    orders = orders.dropna(subset=["date"])
    
    # Mark stockout days
    stockout_days_set = set(zip(stockout_days["SKU"], stockout_days["date"].dt.date))
    orders["is_stockout"] = orders.apply(
        lambda row: (str(row["SKU"]), pd.to_datetime(row["date"]).date()) in stockout_days_set,
        axis=1
    )
    
    # Calculate average daily revenue for non-stockout days
    non_stockout_orders = orders[~orders["is_stockout"]].copy()
    
    if len(non_stockout_orders) == 0:
        # Fallback: use all orders
        non_stockout_orders = orders.copy()
    
    sku_daily_revenue = (
        non_stockout_orders.groupby("SKU", as_index=False)
        .agg(
            total_revenue=("LokadNetAmount", "sum"),
            total_days=("date", "nunique")
        )
    )
    sku_daily_revenue["avg_daily_revenue"] = (
        sku_daily_revenue["total_revenue"] / sku_daily_revenue["total_days"]
    ).fillna(0.0)
    
    # Count stockout days per SKU
    stockout_counts = (
        stockout_days.groupby("SKU", as_index=False)
        .agg(stockout_days=("date", "count"))
    )
    
    # Merge and calculate estimated lost revenue
    result = stockout_counts.merge(sku_daily_revenue[["SKU", "avg_daily_revenue"]], on="SKU", how="left")
    result["estimated_lost_revenue"] = result["stockout_days"] * result["avg_daily_revenue"]
    result["estimated_lost_revenue"] = result["estimated_lost_revenue"].fillna(0.0)
    
    # Join SKU metadata
    sku_cols = [c for c in ["SKU", "Ref", "Brand", "Loc"] if c in bundle.sku.columns]
    sku_meta = bundle.sku[sku_cols].drop_duplicates("SKU") if "SKU" in sku_cols else pd.DataFrame(columns=sku_cols)
    
    out = result.merge(sku_meta, on="SKU", how="left")
    
    for c in ["Ref", "Brand", "Loc"]:
        if c not in out.columns:
            out[c] = None
    
    out = out[["SKU", "Ref", "Brand", "Loc", "stockout_days", "avg_daily_revenue", "estimated_lost_revenue"]]
    out = out.sort_values("estimated_lost_revenue", ascending=False).reset_index(drop=True)
    
    return out


# Inventory Optimization Functions

def calculate_safety_stock(
    forecast_mean: float,
    forecast_std: float,
    lead_time_days: int = 7,
    service_level: float = 0.95,
) -> float:
    """
    Calculate safety stock using forecast uncertainty.
    
    Formula: Safety Stock = Z-score * sqrt(lead_time) * forecast_std
    
    Args:
        forecast_mean: Average forecasted demand
        forecast_std: Standard deviation of forecast (uncertainty)
        lead_time_days: Supplier lead time in days
        service_level: Desired service level (0.95 = 95%)
    
    Returns:
        Safety stock quantity
    """
    # Z-score for service level (95% = 1.645, 99% = 2.326)
    z_scores = {0.90: 1.282, 0.95: 1.645, 0.99: 2.326}
    z = z_scores.get(service_level, 1.645)
    
    # Convert lead time to weeks for consistency (assuming weekly forecasts)
    lead_time_weeks = max(1, lead_time_days / 7.0)
    
    # Safety stock calculation
    safety_stock = z * np.sqrt(lead_time_weeks) * forecast_std
    
    return max(0.0, safety_stock)


def calculate_reorder_point(
    avg_daily_demand: float,
    lead_time_days: int,
    safety_stock: float,
) -> float:
    """
    Calculate reorder point (ROP).
    
    Formula: ROP = (Average Daily Demand × Lead Time) + Safety Stock
    
    Args:
        avg_daily_demand: Average daily demand
        lead_time_days: Supplier lead time in days
        safety_stock: Calculated safety stock
    
    Returns:
        Reorder point quantity
    """
    lead_time_demand = avg_daily_demand * lead_time_days
    reorder_point = lead_time_demand + safety_stock
    return max(0.0, reorder_point)


def compute_abc_analysis(bundle: DataBundle) -> pd.DataFrame:
    """
    Perform ABC analysis: classify SKUs by revenue contribution.
    
    - A items: Top 80% of revenue (typically ~20% of SKUs)
    - B items: Next 15% of revenue (typically ~30% of SKUs)
    - C items: Remaining 5% of revenue (typically ~50% of SKUs)
    
    Output columns:
      SKU, Ref, Brand, Loc, total_revenue, cumulative_revenue, cumulative_pct, abc_class
    """
    orders = _prepare_orders(bundle.orders)
    
    if len(orders) == 0:
        return pd.DataFrame(columns=["SKU", "Ref", "Brand", "Loc", "total_revenue", "cumulative_revenue", "cumulative_pct", "abc_class"])
    
    # Aggregate revenue per SKU
    sku_revenue = (
        orders.groupby("SKU", as_index=False)
        .agg(total_revenue=("LokadNetAmount", "sum"))
        .sort_values("total_revenue", ascending=False)
        .reset_index(drop=True)
    )
    
    total_revenue = sku_revenue["total_revenue"].sum()
    
    if total_revenue == 0:
        return pd.DataFrame(columns=["SKU", "Ref", "Brand", "Loc", "total_revenue", "cumulative_revenue", "cumulative_pct", "abc_class"])
    
    # Calculate cumulative revenue and percentage
    sku_revenue["cumulative_revenue"] = sku_revenue["total_revenue"].cumsum()
    sku_revenue["cumulative_pct"] = (sku_revenue["cumulative_revenue"] / total_revenue * 100).round(2)
    
    # Classify ABC
    def classify_abc(cum_pct):
        if cum_pct <= 80:
            return "A"
        elif cum_pct <= 95:
            return "B"
        else:
            return "C"
    
    sku_revenue["abc_class"] = sku_revenue["cumulative_pct"].apply(classify_abc)
    
    # Join SKU metadata
    sku_cols = [c for c in ["SKU", "Ref", "Brand", "Loc"] if c in bundle.sku.columns]
    sku_meta = bundle.sku[sku_cols].drop_duplicates("SKU") if "SKU" in sku_cols else pd.DataFrame(columns=sku_cols)
    
    out = sku_revenue.merge(sku_meta, on="SKU", how="left")
    
    for c in ["Ref", "Brand", "Loc"]:
        if c not in out.columns:
            out[c] = None
    
    out = out[["SKU", "Ref", "Brand", "Loc", "total_revenue", "cumulative_revenue", "cumulative_pct", "abc_class"]]
    
    return out


def calculate_days_of_inventory(bundle: DataBundle) -> pd.DataFrame:
    """
    Calculate Days of Inventory (DOI) for each SKU.
    
    DOI = (Current Stock / Average Daily Demand) * days_in_period
    
    Output columns:
      SKU, Ref, Brand, Loc, StockOnHand, avg_daily_demand, days_of_inventory, status
    """
    orders = _prepare_orders(bundle.orders)
    sku_df = bundle.sku.copy()
    
    # Coerce numeric columns
    for col in ["StockOnHand"]:
        if col in sku_df.columns:
            sku_df[col] = pd.to_numeric(sku_df[col], errors="coerce").fillna(0.0)
    
    if len(orders) == 0:
        return pd.DataFrame(columns=["SKU", "Ref", "Brand", "Loc", "StockOnHand", "avg_daily_demand", "days_of_inventory", "status"])
    
    # Calculate average daily demand per SKU
    orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
    orders = orders.dropna(subset=["date"])
    
    sku_demand = (
        orders.groupby("SKU", as_index=False)
        .agg(
            total_units=("DeliveryQty", "sum"),
            total_days=("date", "nunique")
        )
    )
    sku_demand["avg_daily_demand"] = (
        sku_demand["total_units"] / sku_demand["total_days"]
    ).fillna(0.0)
    
    # Merge with SKU stock
    sku_stock = sku_df[["SKU", "StockOnHand"]].copy()
    result = sku_stock.merge(sku_demand[["SKU", "avg_daily_demand"]], on="SKU", how="left")
    result["avg_daily_demand"] = result["avg_daily_demand"].fillna(0.0)
    
    # Calculate DOI
    result["days_of_inventory"] = np.where(
        result["avg_daily_demand"] > 0,
        result["StockOnHand"] / result["avg_daily_demand"],
        np.inf  # No demand = infinite days
    )
    result["days_of_inventory"] = result["days_of_inventory"].replace([np.inf, -np.inf], 999)
    
    # Status classification
    def classify_status(doi, stock, demand):
        if stock == 0:
            return "Out of Stock"
        elif demand == 0:
            return "No Demand"
        elif doi < 7:
            return "Low Stock"
        elif doi < 30:
            return "Normal"
        elif doi < 90:
            return "High Stock"
        else:
            return "Excess Stock"
    
    result["status"] = result.apply(
        lambda row: classify_status(row["days_of_inventory"], row["StockOnHand"], row["avg_daily_demand"]),
        axis=1
    )
    
    # Join SKU metadata
    sku_cols = [c for c in ["SKU", "Ref", "Brand", "Loc"] if c in bundle.sku.columns]
    sku_meta = bundle.sku[sku_cols].drop_duplicates("SKU") if "SKU" in sku_cols else pd.DataFrame(columns=sku_cols)
    
    out = result.merge(sku_meta, on="SKU", how="left")
    
    for c in ["Ref", "Brand", "Loc"]:
        if c not in out.columns:
            out[c] = None
    
    out = out[["SKU", "Ref", "Brand", "Loc", "StockOnHand", "avg_daily_demand", "days_of_inventory", "status"]]
    out = out.sort_values("days_of_inventory", ascending=True).reset_index(drop=True)
    
    return out


def compute_inventory_recommendation_base(bundle: DataBundle) -> pd.DataFrame:
    """
    Precompute baseline metrics for inventory recommendations.

    Output columns:
      SKU, Ref, Brand, Loc, StockOnHand, avg_daily_demand,
      forecast_mean_weekly, forecast_std_weekly, abc_class
    """
    from src.forecast_service import exponential_smoothing_forecast

    orders = _prepare_orders(bundle.orders)
    sku_df = bundle.sku.copy()

    for col in ["StockOnHand"]:
        if col in sku_df.columns:
            sku_df[col] = pd.to_numeric(sku_df[col], errors="coerce").fillna(0.0)

    if len(orders) == 0 or "SKU" not in sku_df.columns:
        return pd.DataFrame(
            columns=[
                "SKU",
                "Ref",
                "Brand",
                "Loc",
                "StockOnHand",
                "avg_daily_demand",
                "forecast_mean_weekly",
                "forecast_std_weekly",
                "abc_class",
            ]
        )

    orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
    orders = orders.dropna(subset=["date"])
    if len(orders) == 0:
        return pd.DataFrame(
            columns=[
                "SKU",
                "Ref",
                "Brand",
                "Loc",
                "StockOnHand",
                "avg_daily_demand",
                "forecast_mean_weekly",
                "forecast_std_weekly",
                "abc_class",
            ]
        )

    sku_demand = (
        orders.groupby("SKU", as_index=False)
        .agg(
            total_units=("DeliveryQty", "sum"),
            total_days=("date", "nunique"),
        )
    )
    sku_demand["avg_daily_demand"] = (
        sku_demand["total_units"] / sku_demand["total_days"]
    ).fillna(0.0)
    sku_demand["SKU_str"] = sku_demand["SKU"].astype(str)

    avg_daily_map = (
        sku_demand.set_index("SKU_str")["avg_daily_demand"].to_dict()
        if len(sku_demand) > 0
        else {}
    )

    orders["SKU_str"] = orders["SKU"].astype(str)
    orders["period"] = orders["date"].dt.to_period("W").dt.start_time
    weekly = (
        orders.groupby(["SKU_str", "period"], as_index=False)
        .agg(total_units=("DeliveryQty", "sum"))
        .sort_values(["SKU_str", "period"])
        .reset_index(drop=True)
    )

    weekly_groups = {sku: grp for sku, grp in weekly.groupby("SKU_str")} if len(weekly) else {}

    abc_df = compute_abc_analysis(bundle)
    abc_map = (
        abc_df.assign(SKU_str=abc_df["SKU"].astype(str)).set_index("SKU_str")["abc_class"].to_dict()
        if len(abc_df) > 0 and "SKU" in abc_df.columns
        else {}
    )

    stock_map = (
        sku_df.assign(SKU_str=sku_df["SKU"].astype(str))
        .groupby("SKU_str", as_index=False)["StockOnHand"]
        .first()
        .set_index("SKU_str")["StockOnHand"]
        .to_dict()
        if "SKU" in sku_df.columns
        else {}
    )

    results = []
    for sku in sku_df["SKU"].unique():
        sku_str = str(sku)
        current_stock = float(stock_map.get(sku_str, 0.0))
        avg_daily = float(avg_daily_map.get(sku_str, 0.0))

        grp = weekly_groups.get(sku_str)
        if grp is not None and len(grp) >= 2:
            ts_series = grp.set_index("period")["total_units"]
            forecast_mean, forecast_std = exponential_smoothing_forecast(ts_series, horizon=1)
            forecast_mean_weekly = float(forecast_mean[0]) if len(forecast_mean) > 0 else avg_daily * 7
            forecast_std_weekly = float(forecast_std)
        else:
            forecast_mean_weekly = avg_daily * 7
            forecast_std_weekly = avg_daily * 0.3 * 7

        results.append(
            {
                "SKU": sku_str,
                "StockOnHand": current_stock,
                "avg_daily_demand": avg_daily,
                "forecast_mean_weekly": forecast_mean_weekly,
                "forecast_std_weekly": forecast_std_weekly,
                "abc_class": abc_map.get(sku_str, "C"),
            }
        )

    result_df = pd.DataFrame(results)

    sku_cols = [c for c in ["SKU", "Ref", "Brand", "Loc"] if c in bundle.sku.columns]
    sku_meta = bundle.sku[sku_cols].drop_duplicates("SKU") if "SKU" in sku_cols else pd.DataFrame(columns=sku_cols)
    if "SKU" in sku_meta.columns:
        sku_meta = sku_meta.assign(SKU=sku_meta["SKU"].astype(str))

    out = result_df.merge(sku_meta, on="SKU", how="left")

    for c in ["Ref", "Brand", "Loc"]:
        if c not in out.columns:
            out[c] = None

    out = out[
        [
            "SKU",
            "Ref",
            "Brand",
            "Loc",
            "StockOnHand",
            "avg_daily_demand",
            "forecast_mean_weekly",
            "forecast_std_weekly",
            "abc_class",
        ]
    ]
    return out


def build_inventory_recommendations_from_base(
    base: pd.DataFrame,
    lead_time_days: int = 7,
    service_level: float = 0.95,
) -> pd.DataFrame:
    """
    Build inventory recommendations from a precomputed baseline dataframe.
    """
    if len(base) == 0:
        return pd.DataFrame(
            columns=[
                "SKU",
                "Ref",
                "Brand",
                "Loc",
                "StockOnHand",
                "avg_daily_demand",
                "forecast_mean",
                "forecast_std",
                "safety_stock",
                "reorder_point",
                "current_status",
                "abc_class",
                "recommendation",
            ]
        )

    z_scores = {0.90: 1.282, 0.95: 1.645, 0.99: 2.326}
    z = z_scores.get(service_level, 1.645)
    lead_time_weeks = max(1, lead_time_days / 7.0)

    safety_stock = z * np.sqrt(lead_time_weeks) * base["forecast_std_weekly"]
    reorder_point = base["avg_daily_demand"] * lead_time_days + safety_stock

    current_stock = base["StockOnHand"]
    current_status = np.select(
        [
            current_stock == 0,
            current_stock < reorder_point,
            current_stock < reorder_point * 1.5,
        ],
        ["Out of Stock", "Below ROP", "At ROP"],
        default="Above ROP",
    )

    recommendations = []
    for stock, rop in zip(current_stock, reorder_point):
        if stock == 0:
            rec = "URGENT: Reorder immediately"
        elif stock < rop:
            rec = f"Reorder now (current: {stock:.0f} < ROP: {rop:.0f})"
        elif stock < rop * 1.2:
            rec = "Monitor closely - approaching reorder point"
        elif stock > rop * 3:
            rec = "Excess inventory - consider reducing orders"
        else:
            rec = "Stock level optimal"
        recommendations.append(rec)

    out = base.copy()
    out["forecast_mean"] = out["forecast_mean_weekly"]
    out["forecast_std"] = out["forecast_std_weekly"]
    out["safety_stock"] = safety_stock
    out["reorder_point"] = reorder_point
    out["current_status"] = current_status
    out["recommendation"] = recommendations

    out = out[
        [
            "SKU",
            "Ref",
            "Brand",
            "Loc",
            "StockOnHand",
            "avg_daily_demand",
            "forecast_mean",
            "forecast_std",
            "safety_stock",
            "reorder_point",
            "current_status",
            "abc_class",
            "recommendation",
        ]
    ]

    return out


def get_inventory_optimization_recommendations(
    bundle: DataBundle,
    lead_time_days: int = 7,
    service_level: float = 0.95,
) -> pd.DataFrame:
    """
    Generate comprehensive inventory optimization recommendations.
    
    Combines:
    - Safety stock calculations (using forecast uncertainty)
    - Reorder point recommendations
    - Current stock status
    - ABC classification
    
    Output columns:
      SKU, Ref, Brand, Loc, StockOnHand, avg_daily_demand, forecast_mean, forecast_std,
      safety_stock, reorder_point, current_status, abc_class, recommendation
    """
    base = compute_inventory_recommendation_base(bundle)
    return build_inventory_recommendations_from_base(base, lead_time_days, service_level)


# Supplier Performance Functions

def analyze_supplier_performance(bundle: DataBundle) -> pd.DataFrame:
    """
    Analyze supplier performance metrics.
    
    Metrics calculated:
    - Total revenue from supplier
    - Total units delivered
    - Number of orders
    - Average order value
    - Number of unique items (Refs)
    - Number of unique SKUs
    - Average buy price
    - Stock on order value
    
    Output columns:
      Supplier, total_revenue, total_units, nb_orders, avg_order_value, 
      nb_items, nb_skus, avg_buy_price, stock_on_order_value
    """
    orders = _prepare_orders(bundle.orders)
    catalog = bundle.catalog.copy()
    sku_df = bundle.sku.copy()
    
    if len(orders) == 0 or "Supplier" not in catalog.columns:
        return pd.DataFrame(columns=["Supplier", "total_revenue", "total_units", "nb_orders", 
                                     "avg_order_value", "nb_items", "nb_skus", "avg_buy_price", 
                                     "stock_on_order_value"])
    
    # Merge orders with catalog to get supplier
    orders_with_supplier = orders.merge(
        catalog[["Ref", "Supplier"]].drop_duplicates("Ref"),
        on="Ref",
        how="left"
    ).dropna(subset=["Supplier"])
    
    if len(orders_with_supplier) == 0:
        return pd.DataFrame(columns=["Supplier", "total_revenue", "total_units", "nb_orders", 
                                     "avg_order_value", "nb_items", "nb_skus", "avg_buy_price", 
                                     "stock_on_order_value"])
    
    # Aggregate by supplier
    supplier_perf = (
        orders_with_supplier.groupby("Supplier", as_index=False)
        .agg(
            total_revenue=("LokadNetAmount", "sum"),
            total_units=("DeliveryQty", "sum"),
            nb_orders=("OrderId", "nunique"),
            nb_items=("Ref", "nunique"),
        )
    )
    
    supplier_perf["avg_order_value"] = supplier_perf["total_revenue"] / supplier_perf["nb_orders"]
    
    # Get SKU counts and buy prices from catalog
    catalog_supplier = catalog.groupby("Supplier", as_index=False).agg(
        nb_skus=("Ref", "nunique"),
        avg_buy_price=("BuyPrice", lambda x: pd.to_numeric(x, errors="coerce").mean()),
    )
    
    supplier_perf = supplier_perf.merge(catalog_supplier, on="Supplier", how="left")
    supplier_perf["avg_buy_price"] = supplier_perf["avg_buy_price"].fillna(0.0)
    
    # Stock on order value
    for col in ["StockOnOrder", "BuyPrice"]:
        if col in sku_df.columns:
            sku_df[col] = pd.to_numeric(sku_df[col], errors="coerce").fillna(0.0)
    
    # Calculate stock on order value properly
    if "StockOnOrder" in sku_df.columns and "BuyPrice" in sku_df.columns:
        sku_df["stock_value"] = sku_df["StockOnOrder"] * sku_df["BuyPrice"]
        stock_on_order = (
            sku_df.groupby("Supplier", as_index=False)
            .agg(stock_on_order_value=("stock_value", "sum"))
        )
    else:
        stock_on_order = pd.DataFrame(columns=["Supplier", "stock_on_order_value"])
    
    supplier_perf = supplier_perf.merge(stock_on_order, on="Supplier", how="left")
    supplier_perf["stock_on_order_value"] = supplier_perf["stock_on_order_value"].fillna(0.0)
    
    supplier_perf = supplier_perf.sort_values("total_revenue", ascending=False).reset_index(drop=True)
    
    return supplier_perf


def calculate_supplier_lead_times(bundle: DataBundle) -> pd.DataFrame:
    """
    Estimate supplier lead times based on order patterns.
    
    Assumes lead time can be estimated from time between orders for same Ref/SKU.
    This is a simplified approach - in reality, you'd have promised vs actual delivery dates.
    
    Output columns:
      Supplier, estimated_lead_time_days, lead_time_std, nb_samples, reliability_score
    """
    orders = _prepare_orders(bundle.orders)
    catalog = bundle.catalog.copy()
    
    if len(orders) == 0 or "Supplier" not in catalog.columns:
        return pd.DataFrame(columns=["Supplier", "estimated_lead_time_days", "lead_time_std", 
                                     "nb_samples", "reliability_score"])
    
    # Merge orders with catalog
    orders_with_supplier = orders.merge(
        catalog[["Ref", "Supplier"]].drop_duplicates("Ref"),
        on="Ref",
        how="left"
    ).dropna(subset=["Supplier"])
    
    if len(orders_with_supplier) == 0:
        return pd.DataFrame(columns=["Supplier", "estimated_lead_time_days", "lead_time_std", 
                                     "nb_samples", "reliability_score"])
    
    # For each supplier, calculate time between orders (simplified lead time proxy)
    orders_with_supplier = orders_with_supplier.sort_values(["Supplier", "Ref", "date"])
    orders_with_supplier["prev_date"] = orders_with_supplier.groupby(["Supplier", "Ref"])["date"].shift(1)
    orders_with_supplier["days_between"] = (
        orders_with_supplier["date"] - orders_with_supplier["prev_date"]
    ).dt.days
    
    # Filter reasonable lead times (1-90 days)
    lead_times = orders_with_supplier[
        (orders_with_supplier["days_between"] >= 1) & 
        (orders_with_supplier["days_between"] <= 90)
    ].copy()
    
    if len(lead_times) == 0:
        # Fallback: use default lead time
        suppliers = orders_with_supplier["Supplier"].unique()
        return pd.DataFrame({
            "Supplier": suppliers,
            "estimated_lead_time_days": 7.0,
            "lead_time_std": 2.0,
            "nb_samples": 0,
            "reliability_score": 0.5,
        })
    
    # Aggregate by supplier
    supplier_lead_times = (
        lead_times.groupby("Supplier", as_index=False)
        .agg(
            estimated_lead_time_days=("days_between", "mean"),
            lead_time_std=("days_between", "std"),
            nb_samples=("days_between", "count"),
        )
    )
    
    supplier_lead_times["lead_time_std"] = supplier_lead_times["lead_time_std"].fillna(0.0)
    
    # Reliability score: lower std and more samples = higher reliability
    # Normalize: 1.0 = best (low std, many samples), 0.0 = worst
    max_std = supplier_lead_times["lead_time_std"].max() if supplier_lead_times["lead_time_std"].max() > 0 else 1.0
    max_samples = supplier_lead_times["nb_samples"].max() if supplier_lead_times["nb_samples"].max() > 0 else 1.0
    
    supplier_lead_times["reliability_score"] = (
        (1.0 - supplier_lead_times["lead_time_std"] / max_std) * 0.5 +
        (supplier_lead_times["nb_samples"] / max_samples) * 0.5
    ).clip(0.0, 1.0)
    
    return supplier_lead_times.sort_values("reliability_score", ascending=False).reset_index(drop=True)


def get_supplier_ranking(bundle: DataBundle) -> pd.DataFrame:
    """
    Comprehensive supplier ranking combining multiple metrics.
    
    Ranking factors:
    - Revenue contribution (weight: 0.4)
    - Reliability score (weight: 0.3)
    - Order frequency (weight: 0.2)
    - Cost efficiency (weight: 0.1)
    
    Output columns:
      Supplier, total_revenue, reliability_score, nb_orders, avg_order_value,
      estimated_lead_time_days, overall_score, rank
    """
    perf_df = analyze_supplier_performance(bundle)
    lead_times_df = calculate_supplier_lead_times(bundle)
    
    if len(perf_df) == 0:
        return pd.DataFrame(columns=["Supplier", "total_revenue", "reliability_score", "nb_orders", 
                                     "avg_order_value", "estimated_lead_time_days", "overall_score", "rank"])
    
    # Merge performance and lead times
    ranking = perf_df.merge(
        lead_times_df[["Supplier", "estimated_lead_time_days", "reliability_score"]],
        on="Supplier",
        how="left"
    )
    
    ranking["reliability_score"] = ranking["reliability_score"].fillna(0.5)
    ranking["estimated_lead_time_days"] = ranking["estimated_lead_time_days"].fillna(7.0)
    
    # Normalize metrics for scoring (0-1 scale)
    max_revenue = ranking["total_revenue"].max() if ranking["total_revenue"].max() > 0 else 1.0
    max_orders = ranking["nb_orders"].max() if ranking["nb_orders"].max() > 0 else 1.0
    max_order_value = ranking["avg_order_value"].max() if ranking["avg_order_value"].max() > 0 else 1.0
    
    ranking["revenue_score"] = ranking["total_revenue"] / max_revenue
    ranking["order_freq_score"] = ranking["nb_orders"] / max_orders
    ranking["cost_efficiency_score"] = ranking["avg_order_value"] / max_order_value
    
    # Calculate overall score
    ranking["overall_score"] = (
        ranking["revenue_score"] * 0.4 +
        ranking["reliability_score"] * 0.3 +
        ranking["order_freq_score"] * 0.2 +
        ranking["cost_efficiency_score"] * 0.1
    )
    
    # Add rank
    ranking = ranking.sort_values("overall_score", ascending=False).reset_index(drop=True)
    ranking["rank"] = range(1, len(ranking) + 1)
    
    return ranking[["Supplier", "total_revenue", "reliability_score", "nb_orders", 
                   "avg_order_value", "estimated_lead_time_days", "overall_score", "rank"]]


def get_supplier_risk_indicators(bundle: DataBundle) -> pd.DataFrame:
    """
    Identify supplier risk indicators.
    
    Risk factors:
    - High lead time variance (unreliable)
    - Low order frequency (dependency risk)
    - High stock on order (potential overstock)
    - Single item dependency
    
    Output columns:
      Supplier, risk_score, risk_factors, risk_level
    """
    perf_df = analyze_supplier_performance(bundle)
    lead_times_df = calculate_supplier_lead_times(bundle)
    
    if len(perf_df) == 0:
        return pd.DataFrame(columns=["Supplier", "risk_score", "risk_factors", "risk_level"])
    
    risk_df = perf_df.merge(
        lead_times_df[["Supplier", "lead_time_std", "reliability_score"]],
        on="Supplier",
        how="left"
    )
    
    risk_df["lead_time_std"] = risk_df["lead_time_std"].fillna(0.0)
    risk_df["reliability_score"] = risk_df["reliability_score"].fillna(0.5)
    
    # Calculate risk factors
    risk_factors_list = []
    risk_scores = []
    
    for idx, row in risk_df.iterrows():
        factors = []
        score = 0.0
        
        # High lead time variance
        if row["lead_time_std"] > 10:
            factors.append("High lead time variance")
            score += 0.3
        
        # Low reliability
        if row["reliability_score"] < 0.5:
            factors.append("Low reliability")
            score += 0.3
        
        # Low order frequency (dependency risk)
        if row["nb_orders"] < 10:
            factors.append("Low order frequency")
            score += 0.2
        
        # Single item dependency
        if row["nb_items"] == 1:
            factors.append("Single item dependency")
            score += 0.2
        
        # High stock on order
        if row["stock_on_order_value"] > row["total_revenue"] * 0.5:
            factors.append("High stock on order")
            score += 0.1
        
        risk_factors_list.append("; ".join(factors) if factors else "Low risk")
        risk_scores.append(min(1.0, score))
    
    risk_df["risk_score"] = risk_scores
    risk_df["risk_factors"] = risk_factors_list
    
    # Risk level classification
    def classify_risk(score):
        if score >= 0.7:
            return "High"
        elif score >= 0.4:
            return "Medium"
        else:
            return "Low"
    
    risk_df["risk_level"] = risk_df["risk_score"].apply(classify_risk)
    
    return risk_df[["Supplier", "risk_score", "risk_factors", "risk_level"]].sort_values(
        "risk_score", ascending=False
    ).reset_index(drop=True)
