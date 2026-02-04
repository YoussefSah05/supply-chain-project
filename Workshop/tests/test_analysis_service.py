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


def test_stockout_kpis_and_timeseries(databundle):
    kpis = analysis_service.compute_stockout_kpis(databundle)
    assert set(kpis.keys()) == {
        "total_stockout_days",
        "unique_skus_with_stockouts",
        "avg_stockout_duration",
        "max_stockout_duration",
        "stockout_frequency",
    }
    assert kpis["total_stockout_days"] >= 0
    assert kpis["unique_skus_with_stockouts"] >= 0

    ts = analysis_service.get_stockout_time_series(databundle, freq="W")
    assert list(ts.columns) == ["period", "stockout_days", "unique_skus", "stockout_rate"]


def test_stockout_details_tables(databundle):
    top = analysis_service.get_top_stockout_skus(databundle, n=5)
    assert list(top.columns) == [
        "SKU",
        "Ref",
        "Brand",
        "Loc",
        "stockout_days",
        "stockout_periods",
        "avg_duration",
        "max_duration",
    ]

    impact = analysis_service.estimate_stockout_revenue_impact(databundle)
    assert list(impact.columns) == [
        "SKU",
        "Ref",
        "Brand",
        "Loc",
        "stockout_days",
        "avg_daily_revenue",
        "estimated_lost_revenue",
    ]


def test_inventory_analytics(databundle):
    abc = analysis_service.compute_abc_analysis(databundle)
    assert list(abc.columns) == [
        "SKU",
        "Ref",
        "Brand",
        "Loc",
        "total_revenue",
        "cumulative_revenue",
        "cumulative_pct",
        "abc_class",
    ]

    doi = analysis_service.calculate_days_of_inventory(databundle)
    assert list(doi.columns) == [
        "SKU",
        "Ref",
        "Brand",
        "Loc",
        "StockOnHand",
        "avg_daily_demand",
        "days_of_inventory",
        "status",
    ]

    recs = analysis_service.get_inventory_optimization_recommendations(databundle, lead_time_days=7, service_level=0.95)
    assert list(recs.columns) == [
        "SKU",
        "Ref",
        "Brand",
        "Loc",
        "StockOnHand",
        "avg_daily_demand",
        "forecast_mean",
        "forecast_std",
        "safety_stock",
        "reorder_point",
        "current_status",
        "abc_class",
        "recommendation",
    ]


def test_supplier_analytics(databundle):
    perf = analysis_service.analyze_supplier_performance(databundle)
    assert list(perf.columns) == [
        "Supplier",
        "total_revenue",
        "total_units",
        "nb_orders",
        "nb_items",
        "avg_order_value",
        "nb_skus",
        "avg_buy_price",
        "stock_on_order_value",
    ]

    lead = analysis_service.calculate_supplier_lead_times(databundle)
    assert list(lead.columns) == [
        "Supplier",
        "estimated_lead_time_days",
        "lead_time_std",
        "nb_samples",
        "reliability_score",
    ]

    ranking = analysis_service.get_supplier_ranking(databundle)
    assert "Supplier" in ranking.columns
    assert "overall_score" in ranking.columns

    risk = analysis_service.get_supplier_risk_indicators(databundle)
    assert "Supplier" in risk.columns
