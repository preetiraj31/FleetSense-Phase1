---

### 2. `Docs/data_quality_report.md`

```markdown
# FleetSense Data Quality Report (v1.0.0)

## 1. Executive Summary
This report documents the schema enforcement, anomaly filtering, and segmentation controls applied across the 12-month NYC Yellow Taxi dataset stored in `data/warehouse/fleetsense.duckdb`. Across **46,869,519** valid trip records in `fact_trips`, strict boundary rules prevent corrupt timestamps, extreme trip durations, and cross-segment mixing from distorting operational KPIs.

## 2. Warehouse Integrity & Filtering Rules

| Layer / Object | Rule / Filter Applied | Purpose & Operational Impact |
| :--- | :--- | :--- |
| **`raw_trips` (Ingestion)** | Incremental deduplicated load across 12 consecutive months. | Prevents double-counting across overlapping monthly files. |
| **`fact_trips` (SQL Build)** | `tpep_pickup_datetime IS NOT NULL AND PULocationID IS NOT NULL` | Ensures every fact record joins cleanly to `dim_calendar` and `dim_zones`. |
| **`dim_zones` (Segmentation)** | `is_airport = TRUE` strictly isolated to JFK, LaGuardia (LGA), and Newark (EWR); all other zones set to `FALSE`. | Enforces Airport Dispatch client requirement to keep Airport and City metrics separate. |
| **`dim_calendar` (Seasonality)** | Flags ISO holiday weeks via `is_holiday_week`. | Enables standalone holiday-week reporting without diluting normal-week baselines. |
| **`src/metrics.py` (Duration & Utilisation)** | `trip_duration_min > 0 AND trip_duration_min < 360` | Excludes zero/negative durations (clock skew or immediate cancellations) and >6-hour outliers (unclosed meters). |

## 3. Anomaly Handling Decisions
1. **Zero & Negative Trip Durations (`trip_duration_min <= 0`):** Caused by meter resets, immediate trip cancellations, or dropoff timestamps recorded prior to pickup. Retained in `fact_trips` for auditability but excluded from `average_duration()` and `utilisation_proxy()` in `src/metrics.py`.
2. **Extreme Duration Outliers (`trip_duration_min >= 360`):** Trips exceeding 6 hours represent drivers forgetting to end a shift or meter malfunctions rather than valid NYC taxi rides. Capping valid duration at `< 360` minutes prevents massive upward skew in active fleet-hour calculations.
3. **Unmapped or Null Pickup Zones:** Records missing `PULocationID` are filtered during `fact_trips` creation so every trip maps deterministically to either the **Airport** or **City** segment.

## 4. Verified Post-Filter Baseline Counts
After applying warehouse integrity checks and duration bounds in `src/metrics.py`:

* **Airport Segment:** 3,094,574 trips | $53.01 avg fare | 38.45 min avg duration | 1,917,086.03 active fleet hours
* **City Segment:** 43,774,945 trips | $18.21 avg fare | 16.68 min avg duration | 11,917,046.60 active fleet hours
* **Total Valid Warehouse Records:** 46,869,519 trips