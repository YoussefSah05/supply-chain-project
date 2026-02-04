from __future__ import annotations

from fastapi.testclient import TestClient

from src.webapp.backend.main import app


def test_health_endpoint():
    client = TestClient(app)
    res = client.get("/api/health")
    assert res.status_code == 200
    payload = res.json()
    assert payload.get("status") == "ok"
    assert payload.get("mode") in {"embedded", "overrides"}
