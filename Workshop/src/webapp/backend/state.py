from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import pandas as pd

from src.data_loader import DataBundle, load_embedded_data, bundle_from_frames


@dataclass
class AppState:
    # holds the embedded data and optional user overrides
    base: DataBundle
    overrides: Optional[Dict[str, pd.DataFrame]] = None

    def active_bundle(self) -> DataBundle:
        # return base data unless overrides are active
        if self.overrides is None:
            return self.base

        # merge overrides on top of base (partial overrides allowed)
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


def get_active_bundle() -> DataBundle:
    # public accessor used by all routes/services
    return STATE.active_bundle()


def set_override_table(name: str, df: pd.DataFrame) -> None:
    # add or replace a single table override
    if STATE.overrides is None:
        STATE.overrides = {}
    STATE.overrides[name] = df


def clear_overrides() -> None:
    # drop all overrides and revert to embedded data
    STATE.overrides = None


def has_overrides() -> bool:
    # simple flag for current data mode
    return STATE.overrides is not None
