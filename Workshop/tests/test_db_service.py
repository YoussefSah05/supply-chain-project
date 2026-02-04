from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.db_service import get_default_db_path, ingest_frames_to_sqlite, load_bundle_from_sqlite


def test_db_roundtrip(tmp_path: Path):
    db_path = tmp_path / "test.db"
    frames = {
        "Orders": pd.DataFrame(
            [
                {"date": "2024-01-01", "Ref": 1, "SKU": "SKU1", "Loc": "L1", "DeliveryQty": 2, "LokadNetAmount": 10, "OrderId": "O1"}
            ]
        ),
        "SKU": pd.DataFrame([{"SKU": "SKU1", "Ref": 1, "Loc": "L1", "Supplier": "S1"}]),
        "Catalog": pd.DataFrame([{"Ref": 1, "Brand": "B1", "Supplier": "S1"}]),
        "StockOuts": pd.DataFrame([{"date": "2024-01-02", "SKU": "SKU1", "StockOut": 0}]),
    }

    ingest_frames_to_sqlite(db_path, frames)
    bundle = load_bundle_from_sqlite(db_path)

    assert len(bundle.orders) == 1
    assert len(bundle.sku) == 1
    assert len(bundle.catalog) == 1
    assert len(bundle.stockouts) == 1


def test_default_db_path_points_to_runtime():
    path = get_default_db_path()
    assert "runtime" in str(path)
