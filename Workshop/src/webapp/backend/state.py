from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional
from pathlib import Path

import threading
import pandas as pd

from src.data_loader import DataBundle, load_embedded_data, bundle_from_frames
from src.db_service import get_default_db_path, ingest_frames_to_sqlite, load_bundle_from_sqlite


@dataclass
class AppState:
    base: DataBundle
    overrides: Optional[Dict[str, pd.DataFrame]] = None

    db_path: Path = get_default_db_path()
    lock: threading.Lock = field(default_factory=threading.Lock)
    cache: Optional[DataBundle] = None
    version: int = 0

    def active_bundle_in_memory(self) -> DataBundle:
        if self.overrides is None:
            return self.base

        frames = {
            "Orders": self.base.orders,
            "SKU": self.base.sku,
            "Catalog": self.base.catalog,
            "StockOuts": self.base.stockouts,
        }
        frames.update(self.overrides)
        return bundle_from_frames(frames)


# global application state (initialized with embedded data)
STATE = AppState(base=load_embedded_data())

_ingest = {
    "Orders": STATE.base.orders.copy(),
    "SKU": STATE.base.sku.copy(),
    "Catalog": STATE.base.catalog.copy(),
    "StockOuts": STATE.base.stockouts.copy(),
}
ingest_frames_to_sqlite(STATE.db_path, _ingest)
STATE.cache = STATE.base


def get_active_bundle() -> DataBundle:
    # public accessor used by all routes/services
    if STATE.cache is not None:
        return STATE.cache
    bundle = load_bundle_from_sqlite(STATE.db_path)
    STATE.cache = bundle
    return bundle


def set_override_table(name: str, df: pd.DataFrame) -> None:
    # add or replace a single table override
    if STATE.overrides is None:
        STATE.overrides = {}
    STATE.overrides[name] = df

    # Rebuild full active dataset -> ingest into SQLite
    with STATE.lock:
        active = STATE.active_bundle_in_memory()
        frames = {
            "Orders": active.orders,
            "SKU": active.sku,
            "Catalog": active.catalog,
            "StockOuts": active.stockouts,
        }
        ingest_frames_to_sqlite(STATE.db_path, frames)
        STATE.cache = active
        STATE.version += 1


def clear_overrides() -> None:
    # drop all overrides and revert to embedded data
    STATE.overrides = None
    with STATE.lock:
        frames = {
            "Orders": STATE.base.orders,
            "SKU": STATE.base.sku,
            "Catalog": STATE.base.catalog,
            "StockOuts": STATE.base.stockouts,
        }
        ingest_frames_to_sqlite(STATE.db_path, frames)
        STATE.cache = STATE.base
        STATE.version += 1


def has_overrides() -> bool:
    # simple flag for current data mode
    return STATE.overrides is not None


def get_data_version() -> int:
    return STATE.version
