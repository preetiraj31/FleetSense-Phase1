# CR-2 impact estimate (written 28 Dec 2026, after the 21 Dec issue date)

## Request
Forecasts for four-hour shifts with a prediction interval, and a report of how often the interval contained the actual value.

## Impact
| Area | Change needed | Estimate |
| --- | --- | --- |
| Data | Sum hourly pickups into six shifts a day (00-04, 04-08, and so on) | 2 hours |
| Model | Shift forecast and interval. Plan: range from past backtest errors of shift totals, per zone group | 5 hours |
| Evaluation | Coverage report by zone group, airports and holiday weeks, with a test | 3 hours |
| API | New shift endpoint with lower and upper values | 3 hours |
| Dashboard and docs | Show the range, update model card and runbook | 3 hours |

Total: about 16 hours of work.

## Risks
- Hourly interval limits cannot simply be added up to get a shift interval.
- Holiday weeks are few, so their coverage figure will be uncertain.
- Release is due 7 Jan 2027, so the interval method should stay simple.

## Status
Implemented after this estimate (28 Dec 2026): shift forecasts, range and API endpoints. Coverage is reported in `Docs/model_card.md`. Holiday-week coverage and dashboard changes are not done.
