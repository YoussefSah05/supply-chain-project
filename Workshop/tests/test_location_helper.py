"""
Tests for src/location_helper.py

We test:
- load_locations(path=...) with a temp JSON
- week_start returns Monday
- scale_height_m handles None/NaN/negative and respects bounds
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src import location_helper


def test_load_locations_from_temp_file(tmp_path: Path):
    payload = {"hello": "world", "locations": [{"id": 1}]}
    p = tmp_path / "locations.json"
    p.write_text(json.dumps(payload), encoding="utf-8")

    loaded = location_helper.load_locations(p)
    assert loaded == payload


def test_week_start_is_monday():
    d = pd.Timestamp("2024-01-10")  # Wednesday
    ws = location_helper.week_start(d)
    assert ws.weekday() == 0  # Monday


def test_scale_height_m_invariants():
    min_h, max_h = 3000.0, 120000.0

    assert min_h <= location_helper.scale_height_m(None, min_h=min_h, max_h=max_h) <= max_h
    assert min_h <= location_helper.scale_height_m(float("nan"), min_h=min_h, max_h=max_h) <= max_h
    assert min_h <= location_helper.scale_height_m(-10, min_h=min_h, max_h=max_h) <= max_h

    h0 = location_helper.scale_height_m(0, min_h=min_h, max_h=max_h)
    h1 = location_helper.scale_height_m(1, min_h=min_h, max_h=max_h)
    h10 = location_helper.scale_height_m(10, min_h=min_h, max_h=max_h)
    assert h0 <= h1 <= h10

    assert location_helper.scale_height_m(10**30, min_h=min_h, max_h=max_h) == max_h
