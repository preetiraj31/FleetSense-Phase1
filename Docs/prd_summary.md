# FleetSense Phase 2: PRD Summary

Team FleetSense · LogicVeda Internship · Source: Project Requirements Document LV-DS-FLEETSENSE-P2, v1.0

## Goal

Build a system that forecasts hourly taxi pickups for every zone for the next seven days (168 hours), compares it honestly with a naive baseline, and serves the forecast through a FastAPI prediction service. The release is v2.0.0, built during 7 Dec 2026 to 7 Jan 2027, and due on 7 Jan 2027 at 11:59 pm IST.

## Why it matters

MetroCab, a fictional New York City taxi fleet, plans drivers and vehicles from last week’s spreadsheet. Cars sit idle in some zones while riders wait in others. A reliable forecast lets operations place vehicles where riders will be.

## Data window

Public NYC TLC trip records from Sep 2025 to Aug 2026 (monthly Parquet files) with the taxi-zone lookup table, stored in DuckDB from Phase 1. Raw data is downloaded by script and is never committed to the repository.

## Our business question

Our client is Renata Okonkwo-Hale, Airport Dispatch Operations. She wants hourly pickup forecasts for the airport zones, separate from the city forecast, and accuracy reported separately for holiday weeks. The PRD requires this question to have its own target, its own evaluation and its own section in the model card, covered by at least one automated test or reproducible analysis (FR-2.08, AC-2.5).

## What we must deliver

- Feature pipeline (lag, rolling and calendar features, with holiday flags), built by tested functions.
- Seasonal-naive baseline (same hour last week), scored first and reported next to every model.
- At least two model families compared, for example LightGBM and SARIMA.
- Rolling-origin backtest with at least three folds, with error overall, by zone group and by hour band.
- Every run logged in MLflow, with parameters, data version, metrics and model.
- FastAPI service with input validation, a version endpoint and OpenAPI docs, plus a model card, runbook and release notes.
- Change request CR-2 (issued 21 Dec): four-hour shift forecasts with a prediction interval, and a report of how often the interval contained the actual value.

## How success is judged

- The model beats the baseline overall, and the report names the segments where it does not.
- No leakage: splits are by time, and features use only information available at forecast time.
- API answers in under 300 ms at p95, and one command rebuilds everything from raw data.
- CI passes on the release tag, with unit tests, secret scanning and data-quality checks.

## Key dates

| Milestone | Date |
| --- | --- |
| Design document approved | 9 Dec 2026 |
| Features, time split and baseline scored; MLflow running | 11 Dec 2026 |
| Candidate models trained and compared | 20 Dec 2026 |
| Change request CR-2 issued | 21 Dec 2026 |
| Submission window opens | 2 Jan 2027 |
| Release v2.0.0 submitted | 7 Jan 2027, 11:59 pm IST |

