import pandas as pd
from dataclasses import dataclass
from analysis_service import compute_global_kpis, get_top_items_by_revenue, get_global_sales_time_series
from forecast_service import get_sku_time_series, simple_mean_forecast, get_sku_forecast

@dataclass
class DataBundle:
    catalog: pd.DataFrame
    skus: pd.DataFrame
    orders: pd.DataFrame
    stockouts: pd.DataFrame

catalog = pd.DataFrame([
{"Ref": "R1", "Category": "C1", "Brand": "B1", "Supplier": "S1"},
{"Ref": "R2", "Category": "C1", "Brand": "B2", "Supplier": "S1"},
])

skus = pd.DataFrame([
{"Sku": "SKU1"},
{"Sku": "SKU2"},
])

orders = pd.DataFrame([
{"Sku": "SKU1", "Date": "2025-01-01", "Ref": "R1", "DeliveryQty": 2, "LokadNetAmount": 20, "OrderId": "O1", "Client": "CL1", "SalesChannel": "Store", "Loc": "L1"},
{"Sku": "SKU1", "Date": "2025-01-08", "Ref": "R1", "DeliveryQty": 1, "LokadNetAmount": 10, "OrderId": "O2", "Client": "CL1", "SalesChannel": "Store", "Loc": "L1"},
{"Sku": "SKU2", "Date": "2025-01-08", "Ref": "R2", "DeliveryQty": 3, "LokadNetAmount": 45, "OrderId": "O3", "Client": "CL2", "SalesChannel": "Web", "Loc": "L1"},
])

stockouts = pd.DataFrame(columns=["Sku", "Date", "StockOut"])

data = DataBundle(catalog=catalog, skus=skus, orders=orders, stockouts=stockouts)

print(compute_global_kpis(data))
print(get_top_items_by_revenue(data, n=10))
print(get_global_sales_time_series(data, freq="W"))
print(get_global_sales_time_series(data, freq="M"))
print("---------------------------------")
print(get_sku_time_series(data, "SKU1", freq="W"))
print("---------------------------------")
print(get_sku_time_series(data, "SKU2", freq="W"))
print("---------------------------------")
print(get_sku_time_series(data, "SKU_DOES_NOT_EXIST", freq="W"))
print("---------------------------------")
hist_sku1 = get_sku_time_series(data, "SKU1", freq="W")
ts1 = hist_sku1.set_index("period")["total_units"]
print("TS SKU1:", ts1.to_dict())
print("---------------------------------")
print("Forecast SKU1:", simple_mean_forecast(ts1, horizon=4, k=3).tolist())
print("---------------------------------")
print("---------------------------------")
print(get_sku_forecast(data, "SKU1", horizon=4, freq="W"))
print("---------------------------------")
print(get_sku_forecast(data, "SKU2", horizon=3, freq="W"))
print("---------------------------------")
print(get_sku_forecast(data, "SKU_DOES_NOT_EXIST", horizon=3, freq="W"))