from __future__ import annotations

import pandas as pd

from src.webapp.backend import state


def test_state_overrides_and_version():
    original_overrides = state.STATE.overrides
    original_cache = state.STATE.cache
    original_version = state.STATE.version

    try:
        state.clear_overrides()
        base = state.STATE.base

        assert not state.has_overrides()
        v0 = state.get_data_version()
        assert v0 >= 0

        override_orders = base.orders.head(1).copy()
        state.set_override_table("Orders", override_orders)
        assert state.has_overrides()
        assert state.get_data_version() == v0 + 1

        active = state.get_active_bundle()
        assert len(active.orders) == 1

        state.clear_overrides()
        assert not state.has_overrides()
        assert state.get_data_version() == v0 + 2
    finally:
        state.STATE.overrides = original_overrides
        state.STATE.cache = original_cache
        state.STATE.version = original_version
