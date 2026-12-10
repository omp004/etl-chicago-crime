"""Extract: download a date range of Chicago crimes from the city's API into data/raw/."""
import io
import os
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://data.cityofchicago.org/resource/ijzp-q8t2.csv"
PAGE_SIZE = 50_000
RAW_DIR = Path("data/raw")

COLUMNS = [
    "id", "case_number", "date", "block", "iucr", "primary_type", "description",
    "location_description", "arrest", "domestic", "beat", "district", "ward",
    "community_area", "fbi_code", "year", "updated_on", "latitude", "longitude",
]


def fetch_page(session: requests.Session, where: str, offset: int) -> pd.DataFrame:
    """Fetch one page of up to PAGE_SIZE rows, retrying up to 3 times on network errors."""
    params = {
        "$select": ",".join(COLUMNS),
        "$where": where,
        "$order": "id",        # paging needs a stable order, or rows get skipped/repeated
        "$limit": PAGE_SIZE,
        "$offset": offset,
    }
    for attempt in range(1, 4):
        try:
            response = session.get(API_URL, params=params, timeout=120)
            response.raise_for_status()
            # dtype=str keeps every value as text; typing happens later in SQL
            return pd.read_csv(io.StringIO(response.text), dtype=str)
        except requests.RequestException as err:
            if attempt == 3:
                raise
            wait = 5 * attempt
            print(f"  request failed ({err}), retrying in {wait}s...")
            time.sleep(wait)


def extract(start_date: str, end_date: str) -> Path:
    """Download all crimes with start_date <= date < end_date and save them as one CSV."""
    where = f"date >= '{start_date}T00:00:00' AND date < '{end_date}T00:00:00'"
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    token = os.getenv("SOCRATA_APP_TOKEN")
    if token:
        session.headers["X-App-Token"] = token  # optional: raises the API's rate limit

    pages = []
    offset = 0
    while True:
        page = fetch_page(session, where, offset)
        print(f"  fetched {len(page):,} rows (offset {offset:,})")
        if page.empty:
            break
        pages.append(page)
        if len(page) < PAGE_SIZE:   # a short page means this was the last one
            break
        offset += PAGE_SIZE

    if not pages:
        raise RuntimeError(f"No rows returned for {start_date} to {end_date}")

    df = pd.concat(pages, ignore_index=True)
    out_path = RAW_DIR / f"crimes_{start_date}_to_{end_date}.csv"
    df.to_csv(out_path, index=False)
    print(f"Saved {len(df):,} rows to {out_path}")
    return out_path


if __name__ == "__main__":
    start, end = os.getenv("START_DATE"), os.getenv("END_DATE")
    if not start or not end:
        raise SystemExit("Set START_DATE and END_DATE in .env first")
    extract(start, end)