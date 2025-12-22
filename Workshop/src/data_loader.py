from dataclasses import dataclass   
import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # project root
DATA_DIR = os.path.join(BASE_DIR, "files")

@dataclass
class DataBundle:
    orders: pd.DataFrame
    sku: pd.DataFrame
    catalog: pd.DataFrame
    stockouts: pd.DataFrame

    def summary(self) -> dict:
        nb_items = self.catalog['Ref'].nunique()
        nb_skus = self.sku['SKU'].nunique()
        nb_orders = self.orders['OrderId'].nunique()
        nb_stockouts = len(self.stockouts)
        return {"nb_items": nb_items, "nb_skus": nb_skus, "nb_orders": nb_orders, "nb_stockouts": nb_stockouts}

# Phase 2 Fonctions de chargement simples

def load_catalog_tsv(file: str) -> pd.DataFrame:
    catalog = pd.read_csv(file, sep="\t")
    required_cols = ["Ref", "Supplier", "BuyPrice", "SellPrice", "Category", "Brand"]
    if all(col in catalog.columns for col in required_cols):
        return catalog
    raise ValueError(f"Missing required columns in catalog file")

def load_sku_tsv(file: str) -> pd.DataFrame:
    sku = pd.read_csv(file, sep="\t")
    required_cols = ["SKU", "Supplier", "Ref", "Loc", "Category", "SubCategory", 
                     "Brand", "StockOnHand", "StockOnOrder", "BackOrder", "BuyPrice", "SellPrice"]
    if all(col in sku.columns for col in required_cols):
        return sku
    raise ValueError(f"Missing required columns in SKU file")

def load_orders_tsv_(file: str) -> pd.DataFrame:
    orders = pd.read_csv(file, sep="\t")
    required_cols = ["date", "Ref", "SKU", "Loc", "DeliveryQty", 
                     "LokadNetAmount", "OrderId", "Client", "SalesChannel"]
    if all(col in orders.columns for col in required_cols):
        return orders
    raise ValueError(f"Missing required columns in orders file")

def load_stockouts_tsv_(file: str) -> pd.DataFrame:
    stockouts = pd.read_csv(file, sep="\t")
    required_cols = ["date", "SKU", "StockOut"]
    if all(col in stockouts.columns for col in required_cols):
        return stockouts
    raise ValueError(f"Missing required columns in stockouts file")

def load_all_data(catalog_file: str, sku_file: str, orders_file: str, stockouts_file: str) -> DataBundle:
    catalog = load_catalog_tsv(catalog_file)
    sku = load_sku_tsv(sku_file)
    orders = load_orders_tsv_(orders_file)
    stockouts = load_stockouts_tsv_(stockouts_file)
    return DataBundle(catalog=catalog, sku=sku, orders=orders, stockouts=stockouts)

# -------- Embedded/Internal TSVs (from files/) --------
def _read_tsv(filename: str) -> pd.DataFrame:
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing data file: {path}")
    return pd.read_csv(path, sep="\t")


def load_embedded_data() -> DataBundle:
    """Loads TSVs shipped with the app (default data source)."""
    return DataBundle(
        orders=_read_tsv("Orders.tsv"),
        sku=_read_tsv("SKU.tsv"),
        catalog=_read_tsv("Catalog.tsv"),
        stockouts=_read_tsv("StockOuts.tsv"),
    )


def bundle_from_frames(frames: dict) -> DataBundle:
    """Build a DataBundle from overridden dataframes."""
    return DataBundle(
        orders=frames["Orders"],
        sku=frames["SKU"],
        catalog=frames["Catalog"],
        stockouts=frames["StockOuts"],
    )
