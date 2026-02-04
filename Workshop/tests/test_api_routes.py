from __future__ import annotations

from fastapi.testclient import TestClient

from src.webapp.backend.main import app


def test_kpis_global_route():
    client = TestClient(app)
    res = client.get("/api/kpis/global")
    assert res.status_code == 200
    payload = res.json()
    assert isinstance(payload, dict)


def test_items_top_by_revenue_route():
    client = TestClient(app)
    res = client.get("/api/items/top-by-revenue?n=3")
    assert res.status_code == 200
    payload = res.json()
    assert isinstance(payload, list)
    assert len(payload) <= 3


def test_misc_routes():
    client = TestClient(app)

    res = client.get("/api/data/summary")
    assert res.status_code == 200
    assert isinstance(res.json(), dict)

    res = client.get("/api/data/mode")
    assert res.status_code == 200

    res = client.get("/api/meta/skus")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    res = client.get("/api/kpis/date-range")
    assert res.status_code == 200
    assert "min" in res.json()
    assert "max" in res.json()

    res = client.get("/api/stockouts/kpis")
    assert res.status_code == 200
    assert isinstance(res.json(), dict)

    res = client.get("/api/stockouts/timeseries?freq=W")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    res = client.get("/api/stockouts/top-skus?n=5")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    res = client.get("/api/inventory/summary")
    assert res.status_code == 200
    assert isinstance(res.json(), dict)

    res = client.get("/api/inventory/abc-analysis")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    res = client.get("/api/inventory/days-of-inventory")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    res = client.get("/api/suppliers/summary")
    assert res.status_code == 200
    assert isinstance(res.json(), dict)

    res = client.get("/api/suppliers/performance")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    res = client.get("/api/suppliers/lead-times")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    res = client.get("/api/suppliers/ranking")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    res = client.get("/api/suppliers/risk")
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_data_table_and_schema_routes():
    client = TestClient(app)

    res = client.get("/api/data/table?name=Orders&limit=5")
    assert res.status_code == 200
    payload = res.json()
    assert payload["name"] == "Orders"
    assert isinstance(payload["rows"], list)

    res = client.get("/api/data/table/schema/Orders")
    assert res.status_code == 200
    payload = res.json()
    assert payload["table"] == "Orders"
    assert isinstance(payload["required_columns"], list)

    res = client.get("/api/data/table?name=BadTable")
    assert res.status_code == 400

    res = client.get("/api/data/table/schema/BadTable")
    assert res.status_code == 400


def test_forecast_and_flows_routes():
    client = TestClient(app)

    skus = client.get("/api/meta/skus").json()
    sku = skus[0] if skus else "UNKNOWN"

    res = client.get(f"/api/forecast/sku?sku={sku}&horizon=2&freq=W&n_samples=10&use_seasonal=false&seed=0")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    date_range = client.get("/api/kpis/date-range").json()
    start = date_range.get("min") or "2020-01-01"
    end = date_range.get("max") or "2020-12-31"

    res = client.get(f"/api/flows/lanes?start={start}&end={end}&top_n=5")
    assert res.status_code == 200
    payload = res.json()
    assert "shop_nodes" in payload
    assert "supplier_nodes" in payload
    assert "flows" in payload
