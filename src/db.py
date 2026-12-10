"""Database helpers shared by every pipeline step."""
import os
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
    with get_engine().begin() as conn:
        conn.exec_driver_sql(sql)
    print(f"Ran sql/{name}")