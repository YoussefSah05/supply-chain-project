"""
Tests for src/analysis_service.py

Covers:
- _prepare_orders: coercion + invalid date drop
- compute_global_kpis
- get_top_items_by_revenue
- get_global_sales_time_series (freq validation)

Technique: assertions + boundary conditions.
"""

from __future__ import annotations

import pandas as pd
import pytest

from src import analysis_service


def test_prepare_orders_coercion_and_drop():
    raw = pd.DataFrame(
        [
            {"date": "2024-01-01", "LokadNetAmount": "10", "DeliveryQty": "2", "OrderId": "A", "SKU": "S", "Ref": 1},
            {"date": "BAD", "LokadNetAmount": "999", "DeliveryQty": "999", "OrderId": "B", "SKU": "S", "Ref": 1},
            {"date": "2024-01-02", "LokadNetAmount": "NOT_NUM", "DeliveryQty": None, "OrderId": "C", "SKU": "S", "Ref": 1},
        ]
    )

    cleaned = analysis_service._prepare_orders(raw)
    assert len(cleaned) == 2  # BAD date row dropped

    row_c = cleaned.loc[cleaned["OrderId"] == "C"].iloc[0]
    assert float(row_c["LokadNetAmount"]) == 0.0
    assert float(row_c["DeliveryQty"]) == 0.0


def test_compute_global_kpis(databundle):
    kpis = analysis_service.compute_global_kpis(databundle)

    assert kpis["total_revenue"] == pytest.approx(30.5)  # 10.5 + 20
    assert kpis["total_units_sold"] == pytest.approx(5.0)  # 2 + 3
    assert kpis["nb_orders"] == 2

    assert kpis["nb_skus"] > 0
    assert kpis["nb_items"] > 0

    assert kpis["date_min"] <= kpis["date_max"]


def test_get_top_items_by_revenue(databundle):
    top = analysis_service.get_top_items_by_revenue(databundle, n=10)

    assert list(top.columns) == ["Ref", "Category", "Brand", "Supplier", "total_units", "total_revenue"]
    assert len(top) >= 1

    revs = top["total_revenue"].to_list()
    assert revs == sorted(revs, reverse=True)


def test_get_global_sales_time_series_invalid_freq_raises(databundle):
    with pytest.raises(ValueError):
        analysis_service.get_global_sales_time_series(databundle, freq="D")


@pytest.mark.parametrize("freq", ["W", "M"])
def test_get_global_sales_time_series_structure(databundle, freq):
    ts = analysis_service.get_global_sales_time_series(databundle, freq=freq)
    assert list(ts.columns) == ["period", "total_units", "total_revenue"]
    assert ts["period"].is_monotonic_increasing
