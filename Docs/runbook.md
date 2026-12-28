# FleetSense Operational Runbook (v1.0.0)

## 1. System Overview
FleetSense is an analytical data pipeline and operations dashboard built on 12 months of NYC Yellow Taxi trip records. It ingests raw trip data into a local DuckDB warehouse (`data/warehouse/fleetsense.duckdb`), builds dimensional and aggregated tables via SQL, computes standardized operational KPIs in Python, and serves insights through Streamlit.

## 2. Repository Structure
```text
FleetSense/
├── Docs/
│   ├── metric_definitions.md     # Standardized KPI formulas and baseline outputs
│   ├── data_quality_report.md    # Validation rules, anomaly handling, and audit summary
│   ├── release_notes.md          # v1.0.0 release summary and known limitations
│   └── runbook.md                # Operational setup and execution guide
├── notebooks/
│   └── eda.ipynb                 # Exploratory data analysis (seasonality, zones, anomalies)
├── sql/
│   └── build_warehouse.sql       # DDL/DML for dim_zones, dim_calendar, fact_trips, hourly_demand_per_zone
├── src/
│   ├── ingest.py                 # Incremental raw trip & taxi zone ingestion
│   └── metrics.py                # Single-source KPI computation module
├── build_tables.py               # Python runner executing sql/build_warehouse.sql
├── dashboard.py                  # Streamlit operations dashboard
└── requirements.txt              # Python dependencies

---

# Phase 2: forecasting and API (v2.0.0)

## Rebuild everything from raw data
```
pip install -r requirements.txt
python rebuild.py
```
Missing monthly files are downloaded to `data/raw/`. Results are written to `reports/`, `artifacts/serving/` and `mlflow.db`.

## Check before release
```
ruff check .
pytest
```

## Run the API locally
```
uvicorn api:app
```
Open http://127.0.0.1:8000/docs

## Deployed service
* URL: https://fleetsense-phase1-05jn.onrender.com/docs
* Host: Render free web service, branch `main`, `PYTHON_VERSION=3.11.9`
* Build: `pip install -r requirements.txt`
* Start: `uvicorn api:app --host 0.0.0.0 --port $PORT`
* Redeploy: Manual Deploy, then Deploy latest commit

## Endpoints
`/health`, `/version`, `/forecast?zone_id=132`, `/shifts?zone_id=132`, `/top-zones`

## If something goes wrong
| Problem | What to do |
| --- | --- |
| First request is very slow | The free server was asleep. Open `/health` and wait. |
| "No files found" | Check that the parquet files are in `data/raw/`. |
| 404 from the API | Check the zone ID or shift start time. |
| Bad release on Render | Roll back to the previous deploy from the Deploys page. |
