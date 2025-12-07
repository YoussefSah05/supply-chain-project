from data_loader import DataBundle
import pandas as pd

def compute_global_kpis(data: DataBundle) -> dict:
    orders = data.orders.copy()

    orders["LokadNetAmount"] = pd.to_numeric(orders["LokadNetAmount"], errors = 'coerce').fillna(0)
    orders["DeliveryQty"] = pd.to_numeric(orders["DeliveryQty"], errors = 'coerce').fillna(0)
    orders["Date"] = pd.to_datetime(orders["Date"], errors="coerce")

    total_revenue = float(orders["LokadNetAmount"].sum())
    total_units_sold = float(orders["DeliveryQty"].sum())

    nb_orders = int(orders["OrderId"].nunique())

    nb_skus = 0
    if data.skus is not None :
        nb_skus = int(data.skus["Sku"].nunique())
    
    nb_items = 0
    if data.catalog is not None :
        nb_items = int(data.catalog["Ref"].nunique())
    
    date_min = orders["Date"].min()
    date_max = orders["Date"].max()

    return {
    "total_revenue": total_revenue,
    "total_units_sold": total_units_sold,
    "nb_orders": nb_orders,
    "nb_skus": nb_skus,
    "nb_items": nb_items,
    "date_min": date_min,
    "date_max": date_max }


def get_top_items_by_revenue(data: DataBundle, n: int = 10) -> pd.DataFrame:
    orders = data.orders.copy()

    orders["DeliveryQty"] = pd.to_numeric(orders["DeliveryQty"], errors="coerce").fillna(0)
    orders["LokadNetAmount"] = pd.to_numeric(orders["LokadNetAmount"], errors="coerce").fillna(0)

    orders_grouped = orders.groupby("Ref", as_index=False).agg(
        total_units = ("DeliveryQty", "sum"),
        total_revenue = ("LokadNetAmount", "sum")
    )

    catalog = data.catalog.copy()
    orders_merged = orders_grouped.merge(catalog, on="Ref", how="left")
    orders_merged = orders_merged[["Ref", "Category", "Brand", "Supplier", "total_units", "total_revenue"]]
    
    orders_merged = orders_merged.sort_values("total_revenue", ascending=False)
    return orders_merged.head(n).reset_index(drop=True)


def get_global_sales_time_series(data: DataBundle, freq: str = "W") -> pd.DataFrame :   #"W" for weekly and "M" for monthly
    orders = data.orders.copy()
    
    orders["Date"] = pd.to_datetime(orders["Date"], errors="coerce")
    orders["DeliveryQty"] = pd.to_numeric(orders["DeliveryQty"], errors="coerce").fillna(0)
    orders["LokadNetAmount"] = pd.to_numeric(orders["LokadNetAmount"], errors="coerce").fillna(0)

    if freq not in ["W", "M"]:
        raise ValueError("freq must be 'W' (week) or 'M' (month).")
    
    orders = orders.dropna(subset=["Date"])
    orders["start_period"] = orders["Date"].dt.to_period(freq).dt.start_time

    orders_grouped = orders.groupby("start_period", as_index=False).agg(
        total_units = ("DeliveryQty", "sum"),
        total_revenue = ("LokadNetAmount", "sum")
    )

    orders_grouped = orders_grouped.sort_values("start_period")
    return orders_grouped.reset_index(drop=True)