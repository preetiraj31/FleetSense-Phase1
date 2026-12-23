import pandas as pd

from src import report


def test_report_names_segments_that_lose():
    df = pd.DataFrame({
        "zone_id": [132, 7], "hour_of_day": [1, 17], "pickups": [10, 10],
        "seasonal_naive": [8, 10], "lightgbm": [10, 7], "holt_winters": [None, 9.0],
    })
    out = report.build_report(report.add_segments(df))
    lost = out[(out.model == "lightgbm") & out.loses_to_baseline]
    assert set(lost.value) == {"all", "busy city", "16-19"}