# Chicago Crime ETL Pipeline

An end-to-end data pipeline that extracts 238,000 Chicago Police Department crime records from the City of Chicago's open data API, cleans and transforms them with SQL and pandas, stores them in PostgreSQL, trains a model to predict whether an incident leads to an arrest, and powers an interactive Tableau dashboard.

**[View the interactive dashboard on Tableau Public](https://public.tableau.com/app/profile/om.patel3804/viz/ChicagoCrime2025_17974721092710/Dashboard1)**

![Chicago Crime 2025 dashboard](dashboard/ChicagoCrime.png)

Click any crime type in the bar chart to filter the map and heatmap. The heatmap excludes ~14,600 records with placeholder timestamps (00:00 / 12:00) so they don't create false spikes.

## Data source

[Crimes - 2001 to Present](https://catalog.data.gov/dataset/crimes-2001-to-present), published by the City of Chicago and listed on data.gov (dataset ID `ijzp-q8t2`). It covers reported crime incidents in Chicago from 2001 to the present. This project works with a one-year slice.

## Pipeline

```mermaid
flowchart LR
    A[Chicago Open Data API] -->|Extract| B[Raw CSV]
    B -->|Load| C[(PostgreSQL: raw)]
    C -->|SQL: types + dedup| D[(staging)]
    D -->|SQL: features| E[(analytics)]
    E -->|pandas: clean + validate| F[Clean table]
    F --> G[CSV / Excel export]
    F --> H[Arrest prediction model]
    G --> I[Tableau dashboard]
```

The database is split into three layers, a common pattern on data teams:

- **raw:** exactly what the API returned, untouched
- **staging:** columns typed and duplicate records removed
- **analytics:** cleaned data plus engineered features, ready for modeling and dashboards

## Tech stack

- **Language:** Python (pandas, requests, SQLAlchemy)
- **Database:** PostgreSQL
- **Machine learning:** scikit-learn (logistic regression)
- **Visualization:** Tableau Public

## Project structure

```
├── src/
│   ├── extract.py       paged API download → data/raw/
│   ├── db.py            shared database helpers
│   ├── load_raw.py      CSV → raw.crimes
│   ├── transform.py     pandas cleaning + validation gate
│   ├── load.py          export to CSV / Excel / sample
│   └── model.py         arrest prediction model
├── sql/
│   ├── 00_create_schemas.sql
│   ├── 01_staging.sql   type casting + deduplication
│   └── 02_features.sql  feature engineering
├── notebooks/eda.ipynb  exploratory analysis behind every cleaning decision
├── reports/metrics.json model results
├── samples/             1,000-row sample of the final output
└── dashboard/           dashboard screenshot
```

## Running locally

**Prerequisites:** Python 3.11+ and PostgreSQL

```bash
git clone https://github.com/YOUR-USERNAME/etl-chicago-crime.git
cd etl-chicago-crime
python -m venv .venv
.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create a PostgreSQL database named `chicago_crime`, copy `.env.example` to `.env`, and fill in your database password.

Then run each stage in order from the project root:

```bash
python -m src.extract                                                    # API → data/raw/
python -m src.load_raw                                                   # CSV → raw.crimes
python -c "from src.db import run_sql_file; run_sql_file('01_staging.sql')"   # → staging.crimes
python -c "from src.db import run_sql_file; run_sql_file('02_features.sql')"  # → analytics.crimes_features
python -m src.transform                                                  # → analytics.crimes_clean
python -m src.load                                                       # → data/processed/ CSV + Excel
python -m src.model                                                      # → models/, reports/metrics.json
```

## Data cleaning decisions

| Decision | What I did | Why |
|---|---|---|
| Duplicate records | Kept the most recently updated row per `id` | The API can return a record more than once; none were found in the 2025 data |
| Missing ward / community area | Dropped 9 rows | Too few to matter, and simpler than guessing a location |
| Invalid community area | Dropped 323 rows with `community_area = 0` (0.14%) | 0 isn't one of Chicago's 77 areas; it's a placeholder for unassigned |
| Missing location description | Filled 1,253 rows (0.5%) with `UNKNOWN` | Keeps the rows; missing location is itself informative (0.2% arrest rate, mostly offenses like online fraud) |
| Missing coordinates | Kept 2,493 rows (1.0%) with NULL lat/long | Coordinates are only used for maps, so there's no reason to drop the incidents |
| Out-of-bounds coordinates | Validation step blanks any outside Chicago | Prevents stray points on the dashboard map |
| Rare crime types | Types with fewer than 100 incidents grouped as `OTHER` | Too rare to learn from; high-arrest small types (liquor, prostitution, concealed carry) stay separate |
| 130 location values | Grouped into 8 categories (residence, street/outdoor, commercial, etc.) | Many values describe the same kind of place under different names |
| Default timestamps | Added a `default_time` flag for records at exactly 00:00 or 12:00 | ~14,600 records use these as placeholders when the real time is unknown, creating false spikes at midnight and noon |

## Results

Logistic regression trained on January–September 2025 (180,833 incidents) and tested on October–December 2025 (57,142 incidents), so the model is evaluated on future data.

| Metric | Value |
|---|---|
| Test-set arrest rate | 15.3% |
| Baseline accuracy (always predict "no arrest") | 84.7% |
| Model accuracy | 76.9% |
| **Model ROC AUC** | **0.823** |
| ROC AUC using only the `police_initiated` flag | 0.650 |
| Arrests caught (recall) | 66.8% |
| Precision when predicting arrest | 36.0% (2.4× the base rate) |

**Key findings**

- **Arrests split into two regimes.** Police-initiated offenses (narcotics, weapons, liquor law) are arrested 78–98% of the time; victim-reported crimes (theft, burglary, vehicle theft) only 3–10%. This flag is the single strongest predictor.
- **Engineered features add real signal.** The full model reaches 0.823 ROC AUC versus 0.650 for the police-initiated flag alone.
- **Default timestamps predict lower arrest rates.** The model learned that incidents with placeholder times are less likely to end in arrest, consistent with late reporting.
- **Accuracy is the wrong metric here.** Always predicting "no arrest" scores 84.7% but catches nothing; the model trades some accuracy to catch two-thirds of arrests.

Full metrics: [`reports/metrics.json`](reports/metrics.json)

## A note on the data

The model predicts *recorded arrests*, which reflect policing practices and reporting patterns, not just the incidents themselves. Higher arrest rates in some neighborhoods may reflect more police-initiated enforcement rather than more crime. Results should be read with that limitation in mind.

## Possible extensions

- Join community-area population data to compute crimes per 1,000 residents
- Compare logistic regression against a tree-based model (e.g., gradient boosting)
- Run the pipeline on a schedule to keep the dashboard current
