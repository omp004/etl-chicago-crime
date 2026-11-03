# Chicago Crime ETL Pipeline

> 🚧 **In progress.** See the [roadmap](#roadmap) for current status.

An end-to-end data pipeline that extracts Chicago Police Department crime records from the City of Chicago's open data API, cleans and transforms them with SQL and pandas, stores them in PostgreSQL, trains a model to predict whether an incident leads to an arrest, and exports the cleaned data to CSV and Excel for an interactive dashboard.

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
    G --> I[Dashboard]
```

The database is split into three layers, a common pattern on data teams:

- **raw:** exactly what the API returned, untouched
- **staging:** columns typed and duplicate records removed
- **analytics:** cleaned data plus engineered features, ready for modeling and dashboards

## Tech stack

- **Language:** Python (pandas, requests, SQLAlchemy)
- **Database:** PostgreSQL
- **Machine learning:** scikit-learn (logistic regression)
- **Visualization:** Tableau or Power BI (planned)

## Roadmap

- [x] Project setup (Python environment, PostgreSQL)
- [ ] Extract one year of records from the API
- [ ] Load raw data into PostgreSQL
- [ ] Staging layer: type casting and deduplication in SQL
- [ ] Exploratory data analysis
- [ ] Feature engineering in SQL (time of day, season, weekend-night flag, location groups)
- [ ] Cleaning, null handling, and validation in pandas
- [ ] Export cleaned data to CSV and Excel
- [ ] Train and evaluate an arrest prediction model
- [ ] Build an interactive dashboard
- [ ] Write up results

## Running locally

**Prerequisites:** Python 3.11+ and PostgreSQL

```bash
git clone https://github.com/omp004/etl-chicago-crime.git
cd etl-chicago-crime
python -m venv .venv
.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create a PostgreSQL database named `chicago_crime`, then add a `.env` file in the project root:

```
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/chicago_crime
```

Pipeline run instructions will be added as each stage is completed.

## A note on the data

The model predicts *recorded arrests*, which reflect policing practices and reporting patterns, not just the incidents themselves. Results should be read with that limitation in mind.

## Results

Coming once the model is trained.