import pandas as pd

from src import airport_eval


def test_airports_and_week_types_are_scored_separately():
    preds = pd.DataFrame({
        "week_type": ["holiday", "holiday", "normal"],
        "zone_id": [132, 138, 132],
        "pickups": [10, 10, 10],
        "seasonal_naive": [6, 9, 9],
        "lightgbm": [9, 7, 10],
    })

    out = airport_eval.summarise(preds).set_index(["week_type", "airport"])

    assert out.loc[("holiday", "JFK"), "beats_baseline"]
    assert not out.loc[("holiday", "LaGuardia"), "beats_baseline"]
    assert out.loc[("normal", "JFK"), "lightgbm_mae"] == 0
