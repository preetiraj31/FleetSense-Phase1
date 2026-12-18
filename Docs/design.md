# FleetSense Phase 2: Technical Design Document

## 1. Purpose

This document defines how our team will build the Phase 2 release (v2.0.0): hourly demand forecasts per taxi zone for the next seven days, evaluated honestly against a naive baseline and served through an API. It records the targets, features, split design, baseline and API contract that need mentor approval (milestone M2.1).&#32;&#32;&#32;

## 2. Business goal

MetroCab plans drivers and vehicles from last week’s spreadsheet. Phase 2 turns the Phase 1 data foundation into forecasts operations can act on.

- **Goal:** forecast hourly pickups for every zone, for the next 168 hours (seven days).
- **Data window:** TLC trip records from Sep 2025 to Aug 2026, loaded in DuckDB (Phase 1 release v1.0.0).
- **Our client question:** Renata Okonkwo-Hale, Airport Dispatch Operations. She wants hourly pickup forecasts for the airport zones, separate from the city forecast, and accuracy reported separately for holiday weeks. This becomes a target, an evaluation and a model card section (FR-2.08, AC-2.5).

## 3. Targets and metrics

**Target variable:** `pickups` per zone per hour, from the `hourly_demand` table.

**Forecast horizon:** 1 to 168 hours ahead of the forecast origin.

| Metric | Why we use it |
| --- | --- |
| MAE | Easy to explain: average rides we are off by per zone-hour |
| RMSE | Penalises large misses, which matter for dispatch |
| WAPE (sum of absolute errors / sum of actuals) | Scale-free comparison across zones. We avoid MAPE because many zone-hours have zero pickups |

**Success targets (proposal, to be fixed once the baseline is scored):**

- The best model has lower MAE than the seasonal-naive baseline overall (AC-2.1).
- Proposed goal: at least 10% lower MAE than baseline overall. We will revisit this after the baseline is scored.
- The report names every segment where the model does not beat the baseline.
- Airport zones and holiday weeks each have their own target and results.

## 4. Data and quality

- **Source tables:** `fact_trips`, `dim_zones`, `dim_calendar`, `hourly_demand` (one row per zone and hour, with zero-filled hours so there are no gaps).
- **Quality:** the validation suite runs before any downstream step. Failing records go to quarantine with a reason, never silently dropped (NFR-02).
- **Sparse zones:** very low-volume zones give unstable forecasts. We group them (or forecast at a coarser level) and say so in the model card.
- **Data version:** each experiment logs the warehouse build date and row counts, so every result can be reproduced.

## 5. Feature design

Forecasts are made once per week, at a forecast origin T, for hours T+1 to T+168. To avoid leakage (NFR-03), every feature for a target hour t must use only information available at T.

**Key decision:** all lag features use a lag of at least 168 hours. For any target hour t within 168 hours of T, the value at t minus 168 hours is always at or before T, so one set of features works for the whole horizon and nothing from the future is used.

| Feature | Definition | Known at forecast time? |
| --- | --- | --- |
| hour\_of\_day, day\_of\_week | Calendar parts of t | Yes (calendar) |
| is\_holiday | US public holiday flag for the date of t, from `dim_calendar` | Yes (calendar published in advance) |
| lag\_168 | Pickups in the same zone, same hour, one week earlier | Yes |
| lag\_336 | Pickups two weeks earlier | Yes |
| roll\_mean\_168\_336 | Mean pickups over the window 168 to 335 hours before t | Yes |
| zone\_id, zone\_group | Zone identity and group (airport, high-volume, low-volume) | Yes |

Feature functions are written as tested Python or SQL modules, and stored in a `features` table in DuckDB. Rows without enough history (the first 336 hours of each zone) are excluded from training.

## 6. Split design and backtesting

Splits are by time only. No random splits.

**Rolling-origin backtest (expanding window), 4 folds. **Fold dates are fixed as in the table. We will check holiday coverage after the features are built and record any change in the decision log.

| Fold | Train | Evaluate on |
| --- | --- | --- |
| 1 | Sep 2025 to Apr 2026 | May 2026 |
| 2 | Sep 2025 to May 2026 | Jun 2026 |
| 3 | Sep 2025 to Jun 2026 | Jul 2026 |
| 4 | Sep 2025 to Jul 2026 | Aug 2026 |

Inside each evaluation month we move the forecast origin forward week by week, so each week is forecast using only data available at its origin. Errors are reported overall, by zone group, by hour band (for example night, morning peak, midday, evening peak) and for holiday versus non-holiday weeks. We will check that at least one fold includes a major holiday week; if not, we add a holiday-focused evaluation.

## 7. Baseline

**Seasonal-naive:** the forecast for zone z at hour t is the actual pickups for zone z at hour t minus 168 hours. It is scored first, on the same folds, and reported next to every model (FR-02, NFR-04). Every model result is shown as a change against this baseline.

## 8. Candidate models

We compare at least two model families (FR-2.03):

1. **LightGBM:** one global model across all zones, with `zone_id` as a categorical feature. This is our main candidate.
2. **SARIMA (statsmodels):** SARIMA is fitted for the airport zones and a set of high-volume zones.
3. **Random Forest:** only if time allows after the two above.

Tuning time is capped. A simple model that is well evaluated scores higher than a complex one that is not.

**Prediction intervals (preparing for CR-2):** LightGBM quantile models (for example 10% and 90%) or residual-based intervals, summed to four-hour shifts, with interval coverage reported.

## 9. Experiment tracking

Every run is logged in MLflow with parameters, data version, metrics by segment and the model artefact (FR-2.05, NFR-07). Random seeds are fixed and recorded. Any reported number can be regenerated from a tagged commit.

## 10. Prediction API contract (FastAPI)

| Endpoint | Purpose |
| --- | --- |
| `GET /forecast?zone_id=132&start=2026-09-01T00:00` | Seven-day hourly forecast for one zone |
| `GET /version` | Model version, data version, release tag |
| `GET /health` | Service status |
| `GET /docs` | Automatic OpenAPI documentation |

**Response example:**

```json
{
  "zone_id": 132,
  "model_version": "v2.0.0",
  "start": "2026-09-01T00:00:00",
  "horizon_hours": 168,
  "forecast": [
    {"hour": "2026-09-01T00:00:00", "pickups": 41.3},
    {"hour": "2026-09-01T01:00:00", "pickups": 28.7}
  ]
}
```

**Validation:** unknown `zone_id` returns 404; a bad date format returns 422 with a clear message. **Performance:** p95 under 300 ms, by loading the model once at startup and keeping features in memory (NFR-05). After CR-2 we add a shift-level endpoint with prediction intervals.

## 11. Risks and decisions

| Risk | Mitigation |
| --- | --- |
| Leakage makes the model look better than it is | 168-hour minimum lag; feature list reviewed before any tuning |
| Sparse zones give unstable forecasts | Group low-volume zones and state it in the model card |
| Tuning eats the Phase | Evaluation design fixed in week 1; tuning time capped |
| Change request CR-2 arrives on 21 Dec | Keep intervals in mind from the start (quantile models) |

Every questionable analytical choice (filters, metrics, model choice) is recorded in `/docs/decisions`.

## 12. Timeline

| Milestone | Date |
| --- | --- |
| Design document submitted for mentor review | 17 Dec 2026 |
| Feature pipeline, split and baseline scored; MLflow running | Veda Week 2, due 20 Dec |
| Candidate models trained and compared | 20 Dec (PRD) |
| Change request CR-2 issued | 21 Dec |
| Submission window opens | 2 Jan |
| Release v2.0.0 submitted | 7 Jan 2027, 11:59 pm IST |

## 13. Ownership

Tasks are tracked on our GitHub Projects board “FleetSense Phase 2” (issues #23 to #32), with one owner per task. **Team members and owners:**

- **Preeti Raj:** #23 data pipeline review, #24 design doc, #25 feature table, #26 seasonal-naive baseline, #28 time-based split and backtesting.
- **Nasapu Pavan Kumar, Kumkumagunta Umamaheswari and Vishnu Murthy:** the remaining issues, #27 models, #29 MLflow tracking, #30 FastAPI service, #31 dashboard and #32 model card, tests and documentation. Each member takes their issues on the board.

## 
