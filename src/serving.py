"""Build the files the API serves: 7-day forecast, shift intervals, top-10 check."""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from src import features
from src.tracking import data_version
from src.train import lightgbm_forecast

OUT = Path("artifacts/serving")
AIRPORTS = [1, 132, 138]


def future_features(con):
    """Features for the 168 hours after the data ends, using the tested functions."""
    end = con.execute("SELECT max(hour_ts) FROM demand").fetchone()[0]
    con.execute("""
        INSERT INTO demand BY NAME
        SELECT zone_id, $end + h * INTERVAL 1 HOUR AS hour_ts, NULL AS pickups
        FROM (SELECT DISTINCT zone_id FROM demand), range(1, 169) t(h)
    """, {"end": end})
    features.add_lags(con)
    features.add_rolling(con)
    features.add_calendar(con)
    return con.execute("SELECT * FROM features WHERE hour_ts > ?", [end]).df()


def to_shifts(df, columns):
    df = df.assign(shift_start=df.hour_ts.dt.floor("4h"))
    return df.groupby(["zone_id", "shift_start"], as_index=False)[columns].sum()


def scaled_error(df):
    return (df.pickups - df.lightgbm) / np.sqrt(df.lightgbm + 1)


def error_limits(past):
    """10% and 90% error limits, separately for airports and other zones."""
    airport = past.zone_id.isin(AIRPORTS)
    return {flag: scaled_error(past[airport == flag]).quantile([0.1, 0.9]).tolist()
            for flag in (True, False)}


def add_interval(df, limits):
    scale = np.sqrt(df.lightgbm + 1)
    airport = df.zone_id.isin(AIRPORTS)
    low = airport.map({flag: v[0] for flag, v in limits.items()})
    high = airport.map({flag: v[1] for flag, v in limits.items()})
    return df.assign(lower=(df.lightgbm + low * scale).clip(lower=0),
                     upper=df.lightgbm + high * scale)


def coverage(backtest):
    """Set the range on folds 1-2, check how often it holds on fold 3."""
    past = backtest[backtest.shift_start < backtest[backtest.fold == 3].shift_start.min()]
    test = add_interval(backtest[backtest.fold == 3], error_limits(past))
    inside = test.pickups.between(test.lower, test.upper)
    airport = test.zone_id.isin(AIRPORTS)
    return {"all": inside.mean(), "airports": inside[airport].mean(),
            "other_zones": inside[~airport].mean()}


def top10_match(backtest, column):
    """Average share of the predicted top 10 zones that were really in the top 10."""
    shares = []
    for _, g in backtest.groupby("shift_start"):
        predicted = set(g.nlargest(10, column).zone_id)
        actual = set(g.nlargest(10, "pickups").zone_id)
        shares.append(len(predicted & actual) / 10)
    return float(np.mean(shares))


def main():
    source = duckdb.connect("data/features.duckdb", read_only=True)
    history = source.execute("SELECT * FROM features WHERE lag_336h IS NOT NULL").df()
    con = duckdb.connect()
    con.register("saved", source.execute("SELECT zone_id, hour_ts, pickups FROM demand").df())
    con.execute("CREATE TABLE demand AS SELECT * FROM saved")

    future = future_features(con)
    future["lightgbm"] = lightgbm_forecast(history, future, {})

    predictions = pd.read_parquet("data/predictions.parquet")
    backtest = to_shifts(predictions, ["pickups", "lightgbm", "seasonal_naive"])
    folds = predictions.assign(shift_start=predictions.hour_ts.dt.floor("4h"))
    backtest = backtest.merge(folds[["shift_start", "fold"]].drop_duplicates())

    shifts = add_interval(to_shifts(future, ["lightgbm"]), error_limits(backtest))

    OUT.mkdir(parents=True, exist_ok=True)
    future[["zone_id", "hour_ts", "lightgbm"]].to_csv(OUT / "hourly.csv", index=False, float_format="%.2f")
    shifts.to_csv(OUT / "shifts.csv", index=False, float_format="%.2f")
    info = {
        "model_version": "v2.0.0",
        **data_version(history),
        "interval": "80%",
        "coverage_fold3": {k: round(float(v), 3) for k, v in coverage(backtest).items()},
        "top10_match_model": round(top10_match(backtest, "lightgbm"), 3),
        "top10_match_baseline": round(top10_match(backtest, "seasonal_naive"), 3),
    }
    (OUT / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()