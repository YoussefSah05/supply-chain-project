from data_loader import DataBundle
import pandas as pd

def get_sku_time_series(data: DataBundle, sku: str, freq: str = "W") -> pd.DataFrame:
    orders = data.orders.copy()

    orders["Date"] = pd.to_datetime(orders["Date"], errors="coerce")
    orders["DeliveryQty"] = pd.to_numeric(orders["DeliveryQty"], errors="coerce").fillna(0)
    orders["LokadNetAmount"] = pd.to_numeric(orders["LokadNetAmount"], errors="coerce").fillna(0)

    if freq not in ["W", "M"]:
        raise ValueError("freq must be 'W' (week) or 'M' (month).")

    orders = orders.dropna(subset=["Date"])
    orders_sku = orders[orders["Sku"] == sku].copy()

    if len(orders_sku) == 0:
        return pd.DataFrame(columns=["period", "total_units", "total_revenue"])     # Empty Dataframe
    
    orders_sku["period"] = orders_sku["Date"].dt.to_period(freq).dt.start_time

    orders_grouped = orders_sku.groupby("period", as_index=False).agg(
        total_units=("DeliveryQty", "sum"),
        total_revenue=("LokadNetAmount", "sum"),
    )

    orders_grouped = orders_grouped.sort_values("period")
    return orders_grouped.reset_index(drop=True)


def simple_mean_forecast(ts: pd.Series, horizon: int, k: int = 3) -> pd.Series:
    ts_clean = ts.dropna()
    
    if len(ts_clean) == 0: mean_value = 0.0
    else:
        mean_value = float(ts_clean.tail(k).mean())
    
    return pd.Series([mean_value] * horizon)