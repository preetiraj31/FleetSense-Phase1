# FleetSense: NYC Taxi Demand Analytics and Forecasting

FleetSense is a LogicVeda internship project for MetroCab, a fictional taxi operator in New York City. It turns NYC TLC Yellow Taxi data (Sep 2025 to Aug 2026) into a DuckDB warehouse, a Streamlit dashboard and a seven-day hourly demand forecast for each zone.

**Live API:** https://fleetsense-phase1-05jn.onrender.com/docs
(The free server may be slow on the first request.)

## Results
| Model (all zones) | MAE | WAPE |
|---|---|---|
| LightGBM | 3.606 | 0.218 |
| Seasonal-naive baseline | 3.945 | 0.238 |

- LightGBM has 8.6% lower MAE than the baseline (the proposed goal was 10%).
- It beat the baseline for all 3 airports in holiday and normal weeks, although holiday errors are much larger.
- 45,686,886 of 46,869,519 rows passed data quality checks.

## My Contribution (Preeti Raj)
### Phase 1: Data foundation and analytics
- Built the DuckDB fact, zone, calendar and hourly demand tables using SQL
- Worked on metric definitions
- Set up the GitHub repository and branches

### Phase 2: Forecasting and deployment
- Wrote the PRD summary and design document
- Set up CI (ruff, pytest, gitleaks) and organised the repository
- Built the feature pipeline, quality quarantine and leakage tests
- Built the baseline, trained the models and tracked runs in MLflow
- Evaluated airport and holiday-week accuracy
- Deployed the FastAPI service on Render and completed the latency work
- Prepared the model card, runbook and release notes

## API Endpoints
| Endpoint | Purpose |
|---|---|
| `/health` | Service status |
| `/version` | Version |
| `/forecast?zone_id=132` | Hourly forecast for a zone (132 = JFK) |
| `/shifts?zone_id=132` | Four-hour shift totals with an 80% range |
| `/top-zones` | Top 10 zones |

## Tech Stack
Python, SQL, DuckDB, Pandas, Polars, LightGBM, statsmodels, MLflow, FastAPI, Streamlit, pytest, ruff, GitHub Actions, Render

## Project Structure
```text
Docs/        design, model card, runbook, release notes
sql/         warehouse and metric queries
src/         ingestion, quality, features, training, evaluation, serving
tests/       automated tests
reports/     error and airport/holiday reports
artifacts/   prepared forecasts used by the API
api.py       FastAPI service
dashboard.py Streamlit dashboard
rebuild.py   rebuilds the pipeline
```

## How to Run
```bash
git clone https://github.com/preetiraj31/FleetSense-Phase1.git
cd FleetSense-Phase1
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python rebuild.py          # rebuild from raw data (downloads missing files)
uvicorn api:app            # API at http://127.0.0.1:8000/docs
streamlit run dashboard.py # dashboard
```
Tests: `ruff check .` and `pytest`

## Limitations
- Only one year of data, so each holiday is seen for the first time.
- For ranking the top 10 zones, the model is no better than the baseline.
- The 80% range is less reliable for airports.
- New data needs a rebuild and redeploy.

Details: [Model card](Docs/model_card.md) | [Runbook](Docs/runbook.md) | [Release notes](Docs/release_notes.md)

<img width="1903" height="942" alt="FleetSense_forecast_API" src="https://github.com/user-attachments/assets/5e23b17b-71ce-41a8-8c72-ceeb614ce305" />

## Live Demo

<img width="1778" height="920" alt="live_forecast" src="https://github.com/user-attachments/assets/866f94f2-9cd6-4be6-a7f2-bb5ee1f77128" />


