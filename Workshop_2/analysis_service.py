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
