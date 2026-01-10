from __future__ import annotations

from typing import Literal, Optional, List, Dict, Any
from pydantic import BaseModel


class HealthResponse(BaseModel):
    # response for /health endpoint
    status: str
    mode: Literal["embedded", "overrides"]
    nb_orders: int


class GlobalKPIs(BaseModel):
    # aggregated KPIs across the full dataset
    total_revenue: float
    total_units_sold: float
    nb_orders: int
    nb_skus: int
    nb_items: int
    date_min: Optional[str] = None
    date_max: Optional[str] = None


class SalesTSRow(BaseModel):
    # one row of the global sales time series
    period: str
    total_units: float
    total_revenue: float


class TopItemRow(BaseModel):
    # top-selling item breakdown (used in rankings)
    Ref: int
    Category: Optional[str] = None
    Brand: Optional[str] = None
    Supplier: Optional[str] = None
    total_units: float
    total_revenue: float


class ForecastRow(BaseModel):
    # one row of forecast or historical output
    period: str
    kind: Literal["historical", "forecast"]
    mean: float
    p10: Optional[float] = None
    p25: Optional[float] = None
    p50: Optional[float] = None
    p75: Optional[float] = None
    p90: Optional[float] = None
    # sample_0..sample_n may be present but are left flexible
    extra: Optional[Dict[str, Any]] = None


class DataModeResponse(BaseModel):
    # simple wrapper for current data mode
    mode: Literal["embedded", "overrides"]
