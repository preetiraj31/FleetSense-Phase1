# Model card: FleetSense demand forecast v2.0.0

## Model
One global LightGBM model (Poisson objective, 300 trees, learning rate 0.05, seed 42) for all zones.

**Inputs:** zone, pickups 168 and 336 hours earlier, 24-hour and 168-hour rolling means ending 168 hours earlier, hour, weekday, month, weekend flag, holiday flag.

**Output:** hourly pickups per zone for 168 hours, and four-hour shift totals with an 80% range.

## Intended use
Planning driver placement up to seven days ahead. Not for real-time dispatch or safety decisions.

## Data
NYC TLC yellow taxi trips, Sep 2025 to Aug 2026. 46,869,519 rows checked, 45,686,886 used, 1,182,633 quarantined (mostly negative amounts).

## Results
Rolling-origin backtest, 3 one-week folds starting 11, 18 and 25 Aug 2026.

| Scope | Model | MAE | WAPE |
| --- | --- | --- | --- |
| All zones | LightGBM | 3.606 | 0.218 |
| All zones | Seasonal-naive | 3.945 | 0.238 |
| Top 10 zones | LightGBM | 23.651 | 0.165 |
| Top 10 zones | Seasonal-naive | 24.993 | 0.174 |
| Top 10 zones | Holt-Winters | 27.270 | 0.191 |

LightGBM is 8.6% better than the baseline overall. The proposed goal was 10%. Results by zone group and hour band are in `reports/error_report.md`.

## Client question: airports and holiday weeks
Hourly MAE. Reproduce with `python -m src.airport_eval`.

| Week | Airport | LightGBM | Seasonal-naive |
| --- | --- | --- | --- |
| Holiday | Newark | 0.958 | 1.064 |
| Holiday | JFK | 57.486 | 66.129 |
| Holiday | LaGuardia | 60.962 | 62.921 |
| Normal | Newark | 0.689 | 0.774 |
| Normal | JFK | 31.510 | 36.780 |
| Normal | LaGuardia | 25.749 | 30.232 |

The model beats the baseline in all six cases, but errors are much larger in holiday weeks.

## Shift range and top-10 ranking
* The 80% range held 79.0% of the time on fold 3, but only 62.7% for airports.
* The predicted top 10 zones matched 86.7% of the real top 10. The baseline matched 86.8%, so the model adds no value for ranking.

## Limitations
* One year of data: each holiday is seen for the first time.
* Normal weeks come from August only. The design document planned 4 monthly folds and SARIMA; 3 weekly folds and Holt-Winters were used.
* Newark has under one pickup per hour on average, so its percentages are unreliable.
* Range coverage for holiday weeks was not measured.
* The API serves forecasts prepared for the week after the data ends. New data needs a rebuild and redeploy.
