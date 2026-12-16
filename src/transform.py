"""Transform (pandas): clean and validate analytics.crimes_features,
then save the result as analytics.crimes_clean for the model and dashboard."""
import pandas as pd

from src.db import get_engine, read_table

# Rough bounding box around Chicago
LAT_RANGE = (41.6, 42.1)
LON_RANGE = (-88.0, -87.5)

# Columns allowed to contain nulls on purpose (see README cleaning decisions)
ALLOWED_NULLS = {"latitude", "longitude"}

FLAG_COLUMNS = ["police_initiated", "is_weekend", "default_time",
                "is_weekend_night", "domestic", "arrested"]


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Blank out coordinates that fall outside Chicago."""
    has_coords = df["latitude"].notna() & df["longitude"].notna()
    in_chicago = (df["latitude"].between(*LAT_RANGE)
                  & df["longitude"].between(*LON_RANGE))
    bad = has_coords & ~in_chicago
    df.loc[bad, ["latitude", "longitude"]] = None
    print(f"  cleared {bad.sum():,} out-of-bounds coordinates")
    return df


def validate(df: pd.DataFrame) -> None:
    """Stop the pipeline with a clear message if anything looks wrong."""
    errors = []

    if df.empty:
        errors.append("table is empty")
    if not df["id"].is_unique:
        errors.append("duplicate ids")

    nulls = df.isna().sum()
    unexpected = nulls[(nulls > 0) & ~nulls.index.isin(ALLOWED_NULLS)]
    for col, n in unexpected.items():
        errors.append(f"{col} has {n:,} unexpected nulls")

    range_checks = {
        "hour is 0-23": df["hour"].between(0, 23).all(),
        "day_of_week is 1-7": df["day_of_week"].between(1, 7).all(),
        "month is 1-12": df["month"].between(1, 12).all(),
        "community_area is 1-77": df["community_area"].between(1, 77).all(),
    }
    for col in FLAG_COLUMNS:
        range_checks[f"{col} is 0/1"] = df[col].isin([0, 1]).all()

    for check, passed in range_checks.items():
        if not passed:
            errors.append(f"failed check: {check}")

    if errors:
        raise ValueError("Validation failed:\n  " + "\n  ".join(errors))

    print(f"  validation passed: {len(df):,} rows, "
          f"arrest rate {df['arrested'].mean():.1%}, "
          f"{df['latitude'].isna().sum():,} rows without coordinates")


def transform() -> pd.DataFrame:
    df = read_table("crimes_features", "analytics")
    df = clean(df)
    validate(df)
    df.to_sql("crimes_clean", get_engine(), schema="analytics",
              if_exists="replace", index=False, chunksize=10_000, method="multi")
    print("  wrote analytics.crimes_clean")
    return df


if __name__ == "__main__":
    transform()