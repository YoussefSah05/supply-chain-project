from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import pandas as pd

from src.data_loader import DataBundle, load_embedded_data, bundle_from_frames


@dataclass
class AppState:
    base: DataBundle
    overrides: Optional[Dict[str, pd.DataFrame]] = None

    def active_bundle(self) -> DataBundle:
        if self.overrides is None:
            return self.base

        # Merge overrides with base so you can override only one table
        frames = {
            "Orders": self.base.orders,
            "SKU": self.base.sku,
            "Catalog": self.base.catalog,
            "StockOuts": self.base.stockouts,
        }
        frames.update(self.overrides)
        return bundle_from_frames(frames)


STATE = AppState(base=load_embedded_data())


def get_active_bundle() -> DataBundle:
    return STATE.active_bundle()


def set_override_table(name: str, df: pd.DataFrame) -> None:
    if STATE.overrides is None:
        STATE.overrides = {}
    STATE.overrides[name] = df


def clear_overrides() -> None:
    STATE.overrides = None


def has_overrides() -> bool:
    return STATE.overrides is not None
