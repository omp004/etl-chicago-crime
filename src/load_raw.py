"""Load raw: copy the extracted CSV, untouched, into Postgres as raw.crimes."""
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import types

from src.db import get_engine, run_sql_file

RAW_DIR = Path("data/raw")


def load_raw(csv_path: Path) -> int:
    df = pd.read_csv(csv_path, dtype=str)
    df.to_sql(
        "crimes",
        get_engine(),
        schema="raw",
        if_exists="replace",      # re-running replaces the table instead of duplicating rows
        index=False,
        chunksize=10_000,         # insert 10,000 rows per batch
        method="multi",
        dtype={col: types.Text() for col in df.columns},  # every column stored as TEXT
    )
    print(f"Loaded {len(df):,} rows into raw.crimes")
    return len(df)


if __name__ == "__main__":
    start, end = os.getenv("START_DATE"), os.getenv("END_DATE")
    csv_path = RAW_DIR / f"crimes_{start}_to_{end}.csv"
    if not csv_path.exists():
        raise SystemExit(f"{csv_path} not found. Run the extract step first.")
    run_sql_file("00_create_schemas.sql")
    load_raw(csv_path)