from __future__ import annotations

import io
from typing import Dict, Any

import pandas as pd
from fastapi import APIRouter, File, UploadFile, HTTPException
from pydantic import BaseModel

# required schemas for each dataset table
from src.data_loader import CATALOG_REQUIRED, SKU_REQUIRED, ORDERS_REQUIRED, STOCKOUTS_REQUIRED

# helpers to manage embedded vs override datasets
from ..state import get_active_bundle, clear_overrides, set_override_table, has_overrides

router = APIRouter()

# map table names to required columns
REQUIRED_MAP = {
    "Catalog": CATALOG_REQUIRED,
    "SKU": SKU_REQUIRED,
    "Orders": ORDERS_REQUIRED,
    "StockOuts": STOCKOUTS_REQUIRED,
}

VALID_TABLES = set(REQUIRED_MAP.keys())


def _read_upload_tsv(upload: UploadFile) -> pd.DataFrame:
    # read TSV upload into a dataframe
    raw = upload.file.read()
    text = raw.decode("utf-8", errors="replace")
    return pd.read_csv(io.StringIO(text), sep="\t")


def _validate_schema(df: pd.DataFrame, name: str) -> None:
    # check required columns for a given table
    required = REQUIRED_MAP[name]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise HTTPException(status_code=400, detail=f"{name} missing columns: {missing}")


@router.get("/mode")
def mode():
    # expose current data mode for frontend
    return {"mode": "overrides" if has_overrides() else "embedded"}


@router.post("/reset")
def reset_data():
    # drop overrides and revert to embedded data
    clear_overrides()
    return {"ok": True, "mode": "embedded"}


@router.get("/summary")
def summary():
    # dataset-level summary for UI
    bundle = get_active_bundle()
    return bundle.summary()


# Upload all 4 TSVs at once
@router.post("/upload")
async def upload_all(
    catalog: UploadFile = File(...),
    sku: UploadFile = File(...),
    orders: UploadFile = File(...),
    stockouts: UploadFile = File(...),
):
    frames: Dict[str, pd.DataFrame] = {}

    df_catalog = _read_upload_tsv(catalog)
    _validate_schema(df_catalog, "Catalog")
    frames["Catalog"] = df_catalog

    df_sku = _read_upload_tsv(sku)
    _validate_schema(df_sku, "SKU")
    frames["SKU"] = df_sku

    df_orders = _read_upload_tsv(orders)
    _validate_schema(df_orders, "Orders")
    frames["Orders"] = df_orders

    df_stockouts = _read_upload_tsv(stockouts)
    _validate_schema(df_stockouts, "StockOuts")
    frames["StockOuts"] = df_stockouts

    # persist each table as an override
    for k, df in frames.items():
        set_override_table(k, df)

    return {"ok": True, "mode": "overrides"}


class TableResponse(BaseModel):
    # response used by table editor
    name: str
    columns: list[str]
    rows: list[dict]
    required_columns: list[str]


@router.get("/table", response_model=TableResponse)
def get_table(name: str, limit: int = 500):
    """
    Return a dataset table for editing.
    """
    if name not in VALID_TABLES:
        raise HTTPException(status_code=400, detail=f"Invalid table name '{name}'")

    bundle = get_active_bundle()

    df = {
        "Catalog": bundle.catalog,
        "SKU": bundle.sku,
        "Orders": bundle.orders,
        "StockOuts": bundle.stockouts,
    }[name].copy()

    cols = df.columns.tolist()
    rows = df.head(int(limit)).to_dict(orient="records")

    return TableResponse(
        name=name,
        columns=cols,
        rows=rows,
        required_columns=REQUIRED_MAP[name],
    )


class SaveTableRequest(BaseModel):
    # payload for saving edited tables
    name: str
    rows: list[dict]


@router.post("/table")
def save_table(req: SaveTableRequest):
    """
    Replace one dataset table with edited rows.
    """
    if req.name not in VALID_TABLES:
        raise HTTPException(status_code=400, detail=f"Invalid table name '{req.name}'")

    df = pd.DataFrame(req.rows)

    # make sure required columns always exist
    for col in REQUIRED_MAP[req.name]:
        if col not in df.columns:
            df[col] = None

    _validate_schema(df, req.name)

    set_override_table(req.name, df)
    return {"ok": True, "mode": "overrides", "rows": int(len(df))}
