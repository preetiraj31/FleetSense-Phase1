# FleetSense Release Notes — v2.0.0

* Seven-day hourly forecast per zone (LightGBM), 8.6% lower MAE than seasonal-naive.
* Data-quality quarantine, leakage test, MLflow logging and rolling-origin backtest.
* Separate airport and holiday-week evaluation.
* FastAPI service with shift ranges (CR-2) and a top-10 zone ranking.
* One-command rebuild: `python rebuild.py`.

Known limitations are listed in `Docs/model_card.md`.

---

# FleetSense Release Notes — v1.0.0

**Release Date:** December 2026  
**Repository:** `preetiraj31/FleetSense-Phase1`  
**Target Stakeholder:** Renata Okonkwo-Hale, Head of Airport Dispatch Operations (Tarmouth Gateway Desk)

---

## What's New in v1.0.0

### 1. Analytical DuckDB Warehouse (`sql/build_warehouse.sql`, `build_tables.py`)
* Built a 12-month analytical star schema over ~46.9M NYC Yellow Taxi records inside `data/warehouse/fleetsense.duckdb`.
* Created core tables: `dim_zones`, `dim_calendar`, `fact_trips`, and pre-aggregated `hourly_demand_per_zone` for low-latency dashboard queries.

### 2. Centralized KPI Module & Definitions (`src/metrics.py`, `Docs/metric_definitions.md`)
* Implemented single-source functions for **Total Trips**, **Total Revenue**, **Average Fare**, **Average Duration**, and **Utilisation Proxy** (active fleet hours).
* Enforced strict segment separation (`is_airport = TRUE` vs. `FALSE`) across all metric computations so Airport and City figures are never blended.

### 3. Exploratory Analysis & Change Request CR-1 Support
* Completed seasonal demand profiling (hourly, weekday, monthly, and holiday vs. normal weeks) and top/bottom zone rankings (`notebooks/eda.ipynb`).
* Added support for **CR-1** (issued 22 Nov) to compare zone-level revenue with and without tolls and surcharges.

### 4. Operations Dashboard & Documentation (`dashboard.py`, `Docs/`)
* Deployed interactive Streamlit dashboard with date/zone filters, ranked zone tables, hourly demand profiles, and CR-1 revenue breakdown.
* Published operational documentation: `Docs/metric_definitions.md`, `Docs/data_quality_report.md`, `Docs/runbook.md`, and `Docs/release_notes.md`.

## Known Limitations
* **Utilisation Proxy:** Because public NYC TLC yellow taxi records anonymize medallion/vehicle IDs, true idle-vs-active vehicle ratio cannot be measured directly; cumulative active trip-hours (`SUM(trip_duration_min) / 60.0`) is used as the standardized proxy.
* **Local Warehouse Size:** The full 12-month `.duckdb` file is excluded from Git tracking; cloud deployments rely on pre-aggregated tables/Parquet extracts.