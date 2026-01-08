"""
data_loader.py

Goal:
- Provide reliable TSV loading.
- Group dataframes in a DataBundle.

Design notes:
- Tests can target each loader independently (unit tests).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Iterable

import pandas as pd

# Paths (embedded/default data)

# This file is located at: Workshop/files/data_loader.py
# We define project_root as the directory that contains this file.

PROJECT_ROOT = Path(__file__).resolve().parent.parent # we go back to workshop/
DATA_DIR = PROJECT_ROOT / "files"



# Data model

@dataclass(frozen=True)
class DataBundle:
    """
    Container for all dataframes used across the app.

    'frozen=True' makes the bundle immutable (it's a safer choice; avoids accidental mutation).
    """
    orders: pd.DataFrame
    sku: pd.DataFrame
    catalog: pd.DataFrame
    stockouts: pd.DataFrame

    def summary(self) -> dict:
        """
        Small helper used in UI as a log when uploading the files.

        Returns counts based on expected column names.
        """
        return {
            "nb_items": int(self.catalog["Ref"].nunique()) if "Ref" in self.catalog.columns else 0,
            "nb_skus": int(self.sku["SKU"].nunique()) if "SKU" in self.sku.columns else 0,
            "nb_orders": int(self.orders["OrderId"].nunique()) if "OrderId" in self.orders.columns else 0,
            "nb_stockouts": int(len(self.stockouts)),
        }

# Schema validation helpers
def _missing_columns(df: pd.DataFrame, required: Iterable[str]) -> list[str]:
    """Return the list of required columns missing from df."""
    return [c for c in required if c not in df.columns]


def _read_tsv(path: Path) -> pd.DataFrame:
    """
    Read a TSV file from a path.

    Raises:
        FileNotFoundError if file does not exist.
        pandas errors if parsing fails.
    """
    if not path.exists():
        raise FileNotFoundError(f"Missing data file: {path}")
    return pd.read_csv(path, sep="\t")


def _load_tsv_with_schema(file: str | Path, required_cols: list[str], label: str) -> pd.DataFrame:
    """
    Generic loader used by all specific loaders.

    Args:
        file: path to TSV
        required_cols: required column names
        label: human readable label used in error messages

    Raises:
        FileNotFoundError if file is missing
        ValueError if required columns are missing
    """
    path = Path(file)
    df = _read_tsv(path)

    missing = _missing_columns(df, required_cols)
    if missing:
        raise ValueError(f"Missing columns in {label}: {missing}")
    return df



# Public TSV loaders

CATALOG_REQUIRED = ["Ref", "Supplier", "BuyPrice", "SellPrice", "Category", "Brand"]

SKU_REQUIRED = [
    "SKU", "Supplier", "Ref", "Loc", "Category", "SubCategory",
    "Brand", "StockOnHand", "StockOnOrder", "BackOrder", "BuyPrice", "SellPrice"
]

ORDERS_REQUIRED = [
    "date", "Ref", "SKU", "Loc", "DeliveryQty",
    "LokadNetAmount", "OrderId", "Client", "SalesChannel"
]

STOCKOUTS_REQUIRED = ["date", "SKU", "StockOut"]


def load_catalog_tsv(file: str | Path) -> pd.DataFrame:
    """Load Catalog.tsv and validate its schema."""
    return _load_tsv_with_schema(file, CATALOG_REQUIRED, "catalog TSV")


def load_sku_tsv(file: str | Path) -> pd.DataFrame:
    """Load SKU.tsv and validate its schema."""
    return _load_tsv_with_schema(file, SKU_REQUIRED, "SKU TSV")


def load_orders_tsv(file: str | Path) -> pd.DataFrame:
    """Load Orders.tsv and validate its schema."""
    return _load_tsv_with_schema(file, ORDERS_REQUIRED, "orders TSV")


def load_stockouts_tsv(file: str | Path) -> pd.DataFrame:
    """Load StockOuts.tsv and validate its schema."""
    return _load_tsv_with_schema(file, STOCKOUTS_REQUIRED, "stockouts TSV")


def load_all_data(catalog_file: str | Path, sku_file: str | Path, orders_file: str | Path, stockouts_file: str | Path) -> DataBundle:
    """
    Integration-level loader: loads all TSVs and returns a DataBundle.
    """
    return DataBundle(
        catalog=load_catalog_tsv(catalog_file),
        sku=load_sku_tsv(sku_file),
        orders=load_orders_tsv(orders_file),
        stockouts=load_stockouts_tsv(stockouts_file),
    )


# Embedded/Internal TSVs (from Workshop/files/)

def load_embedded_data() -> DataBundle:
    """
    Loads TSVs shipped with the app (default data source).

    Expected file names in DATA_DIR:
      - Orders.tsv
      - SKU.tsv
      - Catalog.tsv
      - StockOuts.tsv
    """
    return DataBundle(
        orders=_read_tsv(DATA_DIR / "Orders.tsv"),
        sku=_read_tsv(DATA_DIR / "SKU.tsv"),
        catalog=_read_tsv(DATA_DIR / "Catalog.tsv"),
        stockouts=_read_tsv(DATA_DIR / "StockOuts.tsv"),
    )


def bundle_from_frames(frames: Mapping[str, pd.DataFrame]) -> DataBundle:
    """
    Build a DataBundle from already-loaded dataframes.

    Required keys:
      - "Orders"
      - "SKU"
      - "Catalog"
      - "StockOuts"
    """
    required_keys = {"Orders", "SKU", "Catalog", "StockOuts"}
    missing = sorted(required_keys - set(frames.keys()))
    if missing:
        raise KeyError(f"Missing frames: {missing}")

    return DataBundle(
        orders=frames["Orders"],
        sku=frames["SKU"],
        catalog=frames["Catalog"],
        stockouts=frames["StockOuts"],
    )
