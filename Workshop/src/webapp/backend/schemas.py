from __future__ import annotations

from typing import Literal, Optional, List, Dict, Any
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    mode: Literal["embedded", "overrides"]
    nb_orders: int


class GlobalKPIs(BaseModel):
    total_revenue: float
    total_units_sold: float
    nb_orders: int
    nb_skus: int
    nb_items: int
    date_min: Optional[str] = None
    date_max: Optional[str] = None


class SalesTSRow(BaseModel):
    period: str
    total_units: float
    total_revenue: float


class TopItemRow(BaseModel):
    Ref: int
    Category: Optional[str] = None
    Brand: Optional[str] = None
    Supplier: Optional[str] = None
    total_units: float
    total_revenue: float


class ForecastRow(BaseModel):
    period: str
    kind: Literal["historical", "forecast"]
    mean: float
    p10: Optional[float] = None
    p25: Optional[float] = None
    p50: Optional[float] = None
    p75: Optional[float] = None
    p90: Optional[float] = None
    # sample_0..sample_99 exist but we don't model them strictly here
    extra: Optional[Dict[str, Any]] = None


class DataModeResponse(BaseModel):
    mode: Literal["embedded", "overrides"]
