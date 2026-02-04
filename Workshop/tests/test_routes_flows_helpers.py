from __future__ import annotations

from src.webapp.backend.routes import flows as flows_routes


def test_scale_height_bounds():
    assert flows_routes._scale_height(None) >= 3000.0
    assert flows_routes._scale_height(-10) >= 3000.0
    assert flows_routes._scale_height(0) >= 3000.0
    assert flows_routes._scale_height(10**12) <= 120000.0
