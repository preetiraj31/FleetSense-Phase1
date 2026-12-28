import pandas as pd

from src import baseline


def test_baseline_scores_every_fold():
    hours = pd.date_range("2026-08-01", "2026-08-31 23:00", freq="h")
    df = pd.DataFrame({"hour_ts": hours, "pickups": 10, "lag_168h": 8})

    results = baseline.evaluate(df)

    assert [r["rows"] for r in results] == [168, 168, 168]
    assert all(r["mae"] == 2 and r["wape"] == 0.2 for r in results)
