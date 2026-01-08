"""
conftest.py

Project layout:
- Workshop/src/ contains the app modules (package "src")
- Workshop/tests/ contains test files

This file provides fixtures and handles TSV file discovery robustly:
"""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]  # Workshop/
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(scope="session")
def project_root() -> Path:
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def tsv_dir(project_root: Path) -> Path:
    """
    Find TSV directory automatically.

    Preferred: Workshop/files/
    Fallback: Workshop/

    Required files:
      - SKU.tsv
      - Catalog.tsv
      - StockOuts.tsv
    """
    candidates = [project_root / "files", project_root]

    required = ["SKU.tsv", "Catalog.tsv", "Orders.tsv", "StockOuts.tsv"]
    for c in candidates:
        if all((c / name).exists() for name in required):
            return c

    raise FileNotFoundError(
        "Could not find TSV files.\n"
        "Expected to find at least: SKU.tsv, Catalog.tsv, Orders.tsv,StockOuts.tsv in one of:\n"
        f"- {project_root / 'files'}\n"
        f"- {project_root}\n"
        "Fix: move the TSVs into Workshop/files/ (recommended), or update tests/conftest.py."
    )


@pytest.fixture(scope="session")
def catalog_df(tsv_dir: Path) -> pd.DataFrame:
    return pd.read_csv(tsv_dir / "Catalog.tsv", sep="\t")


@pytest.fixture(scope="session")
def sku_df(tsv_dir: Path) -> pd.DataFrame:
    return pd.read_csv(tsv_dir / "SKU.tsv", sep="\t")


@pytest.fixture(scope="session")
def stockouts_df(tsv_dir: Path) -> pd.DataFrame:
    return pd.read_csv(tsv_dir / "StockOuts.tsv", sep="\t")


@pytest.fixture()
def orders_df(sku_df: pd.DataFrame) -> pd.DataFrame:
    """
    Synthetic Orders dataframe (fast, deterministic).
    Includes:
    - numeric strings for coercion tests
    - one invalid date row that should be dropped by _prepare_orders
    """
    sku1 = sku_df.iloc[0]
    sku2 = sku_df.iloc[1] if len(sku_df) > 1 else sku_df.iloc[0]

    return pd.DataFrame(
        [
            {
                "date": "2024-01-01",
                "Ref": int(sku1["Ref"]),
                "SKU": str(sku1["SKU"]),
                "Loc": str(sku1["Loc"]),
                "DeliveryQty": "2",
                "LokadNetAmount": "10.5",
                "OrderId": "ORD-001",
                "Client": "C1",
                "SalesChannel": "Online",
            },
            {
                "date": "2024-01-08",
                "Ref": int(sku2["Ref"]),
                "SKU": str(sku2["SKU"]),
                "Loc": str(sku2["Loc"]),
                "DeliveryQty": 3,
                "LokadNetAmount": 20,
                "OrderId": "ORD-002",
                "Client": "C2",
                "SalesChannel": "Retail",
            },
            # invalid date row => should be dropped
            {
                "date": "NOT_A_DATE",
                "Ref": int(sku1["Ref"]),
                "SKU": str(sku1["SKU"]),
                "Loc": str(sku1["Loc"]),
                "DeliveryQty": 999,
                "LokadNetAmount": 999,
                "OrderId": "ORD-BAD",
                "Client": "C3",
                "SalesChannel": "Online",
            },
        ]
    )


@pytest.fixture()
def databundle(orders_df: pd.DataFrame, sku_df: pd.DataFrame, catalog_df: pd.DataFrame, stockouts_df: pd.DataFrame):
    """
    Bundle fixture used across tests:
    - Orders: synthetic (fast)
    - SKU/Catalog/StockOuts: real TSVs
    """
    from src.data_loader import DataBundle
    return DataBundle(
        orders=orders_df,
        sku=sku_df,
        catalog=catalog_df,
        stockouts=stockouts_df,
    )
