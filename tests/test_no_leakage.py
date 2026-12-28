"""No feature may use data from the forecast origin or later."""

from datetime import datetime, timedelta

import duckdb

from src import features

START = datetime(2025, 12, 1)
ORIGIN = START + timedelta(hours=600)
FEATURES = """lag_168h, lag_336h, roll_mean_24h, roll_mean_168h,
              hour_of_day, day_of_week, month, is_weekend, is_holiday"""


def build_features(future_pickups):
    """Features for the 168 hours after ORIGIN, with a chosen 'future'."""
    con = duckdb.connect()
    con.execute("CREATE TABLE demand (zone_id INTEGER, hour_ts TIMESTAMP, pickups INTEGER)")
    rows = []
    for zone in (1, 2):
        for i in range(600 + 168):
            ts = START + timedelta(hours=i)
            rows.append([zone, ts, i * zone if ts < ORIGIN else future_pickups])
    con.executemany("INSERT INTO demand VALUES (?, ?, ?)", rows)
    features.add_lags(con)
    features.add_rolling(con)
    features.add_calendar(con)
    return con.execute(
        f"SELECT zone_id, hour_ts, {FEATURES} FROM features "
        "WHERE hour_ts >= ? ORDER BY zone_id, hour_ts",
        [ORIGIN],
    ).fetchall()


def test_no_feature_uses_data_after_forecast_time():
    # If any feature looked at the future, changing the future would change it.
    assert build_features(0) == build_features(1_000_000)
