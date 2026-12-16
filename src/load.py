"""Load: export analytics.crimes_clean to CSV and Excel for reuse and the dashboard."""
from pathlib import Path

from src.db import read_table

PROCESSED_DIR = Path("data/processed")
SAMPLE_PATH = Path("samples/crimes_clean_sample.csv")
EXCEL_MAX_ROWS = 1_048_575  # Excel's row limit, minus the header row


def export() -> None:
    df = read_table("crimes_clean", "analytics")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)

    csv_path = PROCESSED_DIR / "crimes_clean.csv"
    df.to_csv(csv_path, index=False)
    print(f"  wrote {csv_path} ({csv_path.stat().st_size / 1e6:.1f} MB)")

    xlsx_path = PROCESSED_DIR / "crimes_clean.xlsx"
    if len(df) <= EXCEL_MAX_ROWS:
        print("  writing Excel (this can take a few minutes)...")
        df.to_excel(xlsx_path, index=False, sheet_name="crimes")
        print(f"  wrote {xlsx_path} ({xlsx_path.stat().st_size / 1e6:.1f} MB)")
    else:
        print(f"  skipped Excel: {len(df):,} rows is over Excel's limit")

    # Small random sample committed to GitHub so visitors can see the output format
    df.sample(n=min(1000, len(df)), random_state=42).to_csv(SAMPLE_PATH, index=False)
    print(f"  wrote {SAMPLE_PATH} (1,000-row sample)")


if __name__ == "__main__":
    export()