from __future__ import annotations

import io

import pandas as pd
from starlette.datastructures import UploadFile

from src.webapp.backend.routes import data as data_routes


def test_validate_schema_missing_columns():
    df = pd.DataFrame([{"Ref": 1}])
    result = data_routes._validate_schema(df, "Catalog")
    assert result["valid"] is False
    assert "missing" in result
    assert "Ref" in result["required_columns"]


def test_read_upload_file_csv_and_tsv():
    csv_bytes = io.BytesIO(b"Ref,Brand,Supplier\n1,B1,S1\n")
    csv_file = UploadFile(filename="Catalog.csv", file=csv_bytes)
    csv_df = data_routes._read_upload_file(csv_file)
    assert list(csv_df.columns) == ["Ref", "Brand", "Supplier"]

    tsv_bytes = io.BytesIO(b"SKU\tRef\tLoc\tSupplier\nS1\t1\tL1\tSUP1\n")
    tsv_file = UploadFile(filename="SKU.tsv", file=tsv_bytes)
    tsv_df = data_routes._read_upload_file(tsv_file)
    assert list(tsv_df.columns) == ["SKU", "Ref", "Loc", "Supplier"]
