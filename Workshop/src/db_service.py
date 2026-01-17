# src/db_service.py

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Mapping

import pandas as pd

from src.data_loader import DataBundle

# Table names in SQLite (lowercase)
_TABLES = {
    "Orders": "orders",
    "SKU": "sku",
    "Catalog": "catalog",
    "StockOuts": "stockouts",
}


def get_default_db_path() -> Path:
    """
    DB file stored inside Workshop/runtime/app.db
    """
    project_root = Path(__file__).resolve().parent.parent
    runtime_dir = project_root / "runtime"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    return runtime_dir / "app.db"


def _connect(db_path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def ingest_frames_to_sqlite(db_path: Path | str, frames: Mapping[str, pd.DataFrame]) -> None:
    """
    Replace all tables in SQLite with the provided frames.

    Expected keys: Orders, SKU, Catalog, StockOuts
    """
    conn = _connect(db_path)
    try:
        for k, table in _TABLES.items():
            if k not in frames:
                raise KeyError(f"Missing frame '{k}' to ingest into SQLite")

            df = frames[k].copy()

            # Normalize date columns to ISO strings (SQLite stores as TEXT)
            if k in ("Orders", "StockOuts") and "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"], errors="coerce")
                df["date"] = df["date"].dt.strftime("%Y-%m-%d")

            # Normalize StockOut to integer 0/1
            if k == "StockOuts" and "StockOut" in df.columns:
                s = df["StockOut"].astype(str).str.lower().isin(["true", "1", "yes"])
                df["StockOut"] = s.astype(int)

            df.to_sql(table, conn, if_exists="replace", index=False)

        _create_indexes(conn)
        conn.commit()
    finally:
        conn.close()


def load_bundle_from_sqlite(db_path: Path | str) -> DataBundle:
    """
    Read all tables from SQLite and return a DataBundle (same API as before).
    """
    conn = _connect(db_path)
    try:
        orders = pd.read_sql_query("SELECT * FROM orders", conn)
        sku = pd.read_sql_query("SELECT * FROM sku", conn)
        catalog = pd.read_sql_query("SELECT * FROM catalog", conn)
        stockouts = pd.read_sql_query("SELECT * FROM stockouts", conn)

        # Restore datetime for downstream pandas code
        if "date" in orders.columns:
            orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
        if "date" in stockouts.columns:
            stockouts["date"] = pd.to_datetime(stockouts["date"], errors="coerce")

        return DataBundle(
            orders=orders,
            sku=sku,
            catalog=catalog,
            stockouts=stockouts,
        )
    finally:
        conn.close()


def _create_indexes(conn: sqlite3.Connection) -> None:
    # Orders
    conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(date)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_sku ON orders(SKU)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_ref ON orders(Ref)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_orderid ON orders(OrderId)")

    # SKU
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sku_sku ON sku(SKU)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sku_ref ON sku(Ref)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sku_supplier ON sku(Supplier)")

    # Catalog
    conn.execute("CREATE INDEX IF NOT EXISTS idx_catalog_ref ON catalog(Ref)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_catalog_supplier ON catalog(Supplier)")

    # Stockouts
    conn.execute("CREATE INDEX IF NOT EXISTS idx_stockouts_date ON stockouts(date)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_stockouts_sku ON stockouts(SKU)")
