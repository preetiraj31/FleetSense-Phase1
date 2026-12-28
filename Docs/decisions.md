# FleetSense Analytical Decision Log

This log tracks all major analytical decisions, metric definitions, and filters applied by the Analyst, as required by the FleetSense engineering standards.

## Decision 001: Defining "Holiday Weeks" for Airport Desk Client
* **Context:** The Airport Desk client (Renata Okonkwo-Hale) requested accuracy reporting for "holiday weeks on their own," separated from normal weeks.
* **Decision:** A "holiday week" is analytically defined as the Monday through Sunday (ISO week) that contains a major US public holiday (e.g., Thanksgiving, Christmas, New Year's Day, Independence Day).
* **Impact:** Any forecasting metrics falling within these specific ISO weeks will be filtered into a separate evaluation bucket and displayed on the dedicated Holiday Week tab in the dashboard.

## Decision 002: Categorizing Airport vs. City Zones
* **Context:** The client requires airport and city numbers to be kept apart in every chart and table.
* **Decision:** We will use the official NYC TLC Taxi Zone Lookup CSV to categorize zones. Any `PULocationID` (Pickup Location ID) mapped to the `zone_name` of 'JFK Airport', 'LaGuardia Airport', or 'Newark Airport' will be strictly flagged as `is_airport = True`. All other valid zones will be `is_airport = False`.
* **Impact:** This boolean flag will be used in DuckDB SQL queries to partition the data for the Streamlit dashboard views.

## Decision 003: Data-quality rules before features
* **Context:** Bad trip records would distort hourly pickup counts.
* **Decision:** `src/quality.py` quarantines rows with missing times or zone, unknown zone, pickup outside the data window, dropoff before pickup, or negative distance or amount. The first failed rule is the recorded reason.
* **Impact:** Negative amounts are treated as reversals or disputes, not real demand. Feature counts may be lower than before and models must be re-scored.


## Decision 004: Best model is LightGBM
* **Context:** Three models were compared on 3 rolling-origin folds (28 Dec 2026).
* **Decision:** Use one global LightGBM model. All zones: MAE 3.606 vs 3.945 for seasonal-naive (8.6% better). Top 10 zones: LightGBM 23.651, seasonal-naive 24.993, Holt-Winters 27.270.
* **Limits:** Below the proposed 10% improvement goal. The folds are 3 weeks in August, not the 4 monthly folds in the design document.

## Decision 005: Airport target and holiday evaluation
* **Context:** The client wants airport forecasts separate from the city and holiday weeks reported separately.
* **Decision:** Target is hourly pickups for zones 1 (Newark), 132 (JFK) and 138 (LaGuardia), scored per airport. Holiday weeks start 24 Nov, 22 Dec, 29 Dec 2025 and 29 Jun 2026; the 3 August folds are the normal weeks. Success means lower MAE than seasonal-naive. Reproduce with `python -m src.airport_eval`.
* **Limits:** Data covers one year, so the model has not seen these holidays before. Early folds train on less history, and normal weeks come from August only.

## Decision 006: Shift forecast interval
80% interval from backtest errors, set separately for airports.
Fold 3 coverage: all zones 79.0%, airports 62.7% (below target). Top-10 match: model 86.7%, seasonal-naive 86.8%.

## Decision 007: API latency
p95 is 235 ms with a reused connection and 1024 ms with a new connection per request, measured from India on Render free plan. Target: 300 ms.
