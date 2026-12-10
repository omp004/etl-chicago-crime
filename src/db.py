"""Database helpers shared by every pipeline step."""
import os
import pandas as pd
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

load_dotenv()

SQL_DIR = Path("sql")


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """One shared connection to the database, built from DATABASE_URL in .env."""
    url = os.getenv("DATABASE_URL")
    if not url:
        raise SystemExit("Set DATABASE_URL in .env first")
    return create_engine(url)


def run_sql_file(name: str) -> None:
    """Run every statement in sql/<name> inside one transaction."""
    sql = (SQL_DIR / name).read_text(encoding="utf-8")
    raw = get_engine().raw_connection()
    try:
        with raw.cursor() as cur:
            cur.execute(sql)   # no parameters, so '%' in LIKE patterns is left alone
        raw.commit()
    finally:
        raw.close()
    print(f"Ran sql/{name}")

def read_table(table: str, schema: str) -> pd.DataFrame:
    """Read a whole table into pandas, with plain-string column names.

    pandas returns SQLAlchemy 'quoted_name' column labels here, which
    scikit-learn rejects later, so convert them to normal strings.
    """
    df = pd.read_sql_table(table, get_engine(), schema=schema)
    df.columns = [str(c) for c in df.columns]
    return df