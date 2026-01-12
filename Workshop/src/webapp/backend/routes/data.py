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


def _read_upload_file(upload: UploadFile) -> pd.DataFrame:
    """
    Read uploaded file (CSV or TSV) into a dataframe.
    Auto-detects separator based on file extension or content.
    """
    raw = upload.file.read()
    text = raw.decode("utf-8", errors="replace")
    
    # Detect separator based on filename
    filename_lower = upload.filename.lower() if upload.filename else ""
    if filename_lower.endswith('.tsv'):
        sep = '\t'
    elif filename_lower.endswith('.csv'):
        sep = ','
    else:
        # Try to detect: if first line has tabs, use TSV, else CSV
        first_line = text.split('\n')[0] if '\n' in text else text
        sep = '\t' if '\t' in first_line else ','
    
    return pd.read_csv(io.StringIO(text), sep=sep)


def _validate_schema(df: pd.DataFrame, name: str) -> Dict[str, Any]:
    """
    Validate schema and return detailed validation results.
    Returns dict with: valid (bool), missing (list), extra (list), message (str)
    """
    required = REQUIRED_MAP[name]
    missing = [c for c in required if c not in df.columns]
    extra = [c for c in df.columns if c not in required]
    
    valid = len(missing) == 0
    
    if missing:
        message = f"{name} is missing required columns: {', '.join(missing)}. " \
                 f"Required columns are: {', '.join(required)}"
    else:
        message = f"{name} schema is valid. Required columns present."
        if extra:
            message += f" Additional columns found: {', '.join(extra)}"
    
    return {
        "valid": valid,
        "missing": missing,
        "extra": extra,
        "message": message,
        "required_columns": required,
        "found_columns": df.columns.tolist(),
    }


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

    df_catalog = _read_upload_file(catalog)
    validation = _validate_schema(df_catalog, "Catalog")
    if not validation["valid"]:
        raise HTTPException(status_code=400, detail=validation["message"])
    frames["Catalog"] = df_catalog

    df_sku = _read_upload_file(sku)
    validation = _validate_schema(df_sku, "SKU")
    if not validation["valid"]:
        raise HTTPException(status_code=400, detail=validation["message"])
    frames["SKU"] = df_sku

    df_orders = _read_upload_file(orders)
    validation = _validate_schema(df_orders, "Orders")
    if not validation["valid"]:
        raise HTTPException(status_code=400, detail=validation["message"])
    frames["Orders"] = df_orders

    df_stockouts = _read_upload_file(stockouts)
    validation = _validate_schema(df_stockouts, "StockOuts")
    if not validation["valid"]:
        raise HTTPException(status_code=400, detail=validation["message"])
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

    validation = _validate_schema(df, req.name)
    if not validation["valid"]:
        raise HTTPException(status_code=400, detail=validation["message"])

    set_override_table(req.name, df)
    return {"ok": True, "mode": "overrides", "rows": int(len(df))}


@router.post("/table/upload")
async def upload_table_file(
    name: str,
    file: UploadFile = File(..., description="CSV or TSV file to upload"),
):
    """
    Upload a single table file (CSV or TSV) with validation.
    Returns validation details even if invalid (for user feedback).
    """
    if name not in VALID_TABLES:
        raise HTTPException(status_code=400, detail=f"Invalid table name '{name}'. Valid: {', '.join(VALID_TABLES)}")
    
    try:
        df = _read_upload_file(file)
        validation = _validate_schema(df, name)
        
        if validation["valid"]:
            # Only set override if validation passes
            set_override_table(name, df)
            return {
                "ok": True,
                "mode": "overrides",
                "rows": int(len(df)),
                "validation": validation,
            }
        else:
            # Return validation details for user feedback
            return {
                "ok": False,
                "validation": validation,
                "error": validation["message"],
            }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading file: {str(e)}")


@router.get("/table/schema/{name}")
def get_table_schema(name: str):
    """
    Get the expected schema (required columns) for a table.
    Useful for showing users what format is expected.
    """
    if name not in VALID_TABLES:
        raise HTTPException(status_code=400, detail=f"Invalid table name '{name}'")
    
    required = REQUIRED_MAP[name]
    
    # Get sample from current data to show data types
    bundle = get_active_bundle()
    df = {
        "Catalog": bundle.catalog,
        "SKU": bundle.sku,
        "Orders": bundle.orders,
        "StockOuts": bundle.stockouts,
    }[name]
    
    # Get sample row
    sample_row = df.iloc[0].to_dict() if len(df) > 0 else {}
    
    return {
        "table": name,
        "required_columns": required,
        "all_columns": df.columns.tolist(),
        "sample_row": sample_row,
        "row_count": len(df),
    }
