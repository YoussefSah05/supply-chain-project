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


def test_load_all_data(tsv_dir):
    bundle = data_loader.load_all_data(
        tsv_dir / "Catalog.tsv",
        tsv_dir / "SKU.tsv",
        tsv_dir / "Orders.tsv",
        tsv_dir / "StockOuts.tsv",
    )
    assert bundle.orders is not None
    assert bundle.sku is not None
    assert bundle.catalog is not None
    assert bundle.stockouts is not None


def test_load_embedded_data_uses_files():
    bundle = data_loader.load_embedded_data()
    assert len(bundle.orders) > 0
    assert len(bundle.sku) > 0
    assert len(bundle.catalog) > 0
    assert len(bundle.stockouts) > 0


def test_read_tsv_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        data_loader._read_tsv(tmp_path / "missing.tsv")
