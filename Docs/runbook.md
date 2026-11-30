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