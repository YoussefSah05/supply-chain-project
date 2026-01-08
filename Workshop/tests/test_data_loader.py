"""
Tests for src/data_loader.py

Focus:
- schema validation
- DataBundle.summary

Technique: assertions + negative cases.
"""

from __future__ import annotations

import pandas as pd
import pytest

from src import data_loader


def test_databundle_summary(databundle):
    s = databundle.summary()
    assert isinstance(s, dict)

    assert s["nb_items"] == databundle.catalog["Ref"].nunique()
    assert s["nb_skus"] == databundle.sku["SKU"].nunique()
    assert s["nb_orders"] == databundle.orders["OrderId"].nunique()
    assert s["nb_stockouts"] == len(databundle.stockouts)


def test_load_catalog_missing_columns_raises(tmp_path):
    df = pd.DataFrame([{"Ref": 1, "Supplier": "S"}])
    p = tmp_path / "Catalog.tsv"
    df.to_csv(p, sep="\t", index=False)

    with pytest.raises(ValueError):
        data_loader.load_catalog_tsv(p)


def test_load_sku_missing_columns_raises(tmp_path):
    df = pd.DataFrame([{"SKU": "X", "Supplier": "S"}])
    p = tmp_path / "SKU.tsv"
    df.to_csv(p, sep="\t", index=False)

    with pytest.raises(ValueError):
        data_loader.load_sku_tsv(p)


def test_load_stockouts_missing_columns_raises(tmp_path):
    df = pd.DataFrame([{"date": "2024-01-01", "SKU": "X"}])  # missing StockOut
    p = tmp_path / "StockOuts.tsv"
    df.to_csv(p, sep="\t", index=False)

    with pytest.raises(ValueError):
        data_loader.load_stockouts_tsv(p)


def test_bundle_from_frames_missing_keys_raises(catalog_df, sku_df, stockouts_df):
    frames = {"Catalog": catalog_df, "SKU": sku_df, "StockOuts": stockouts_df}  # missing Orders
    with pytest.raises(KeyError):
        data_loader.bundle_from_frames(frames)
