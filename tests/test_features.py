from datetime import datetime, timedelta

import duckdb
import pytest

from src import features

START = datetime(2025, 12, 22)


@pytest.fixture
def con():
    """Fake data: pickups equals the hour number (0, 1, 2, ...) for one zone."""
    c = duckdb.connect()
    c.execute("CREATE TABLE demand (zone_id INTEGER, hour_ts TIMESTAMP, pickups INTEGER)")
    c.executemany(
        "INSERT INTO demand VALUES (1, ?, ?)",
        [[START + timedelta(hours=i), i] for i in range(200)],
    )
    return c


def row(c, table, column, i):
    query = f"SELECT {column} FROM {table} WHERE hour_ts = ?"
    return c.execute(query, [START + timedelta(hours=i)]).fetchone()[0]


def test_hourly_demand(tmp_path):
    c = duckdb.connect()
    path = str(tmp_path / "trips.parquet")
    c.execute(f"""
        COPY (SELECT 1 AS PULocationID, TIMESTAMP '2025-12-01 00:10' AS tpep_pickup_datetime
              UNION ALL SELECT 1, TIMESTAMP '2025-12-01 02:30')
        TO '{path}' (FORMAT PARQUET)
    """)
    features.hourly_demand(c, path, "2025-12-01", "2025-12-01 03:00")
    got = c.execute("SELECT pickups FROM demand ORDER BY hour_ts").fetchall()
    assert got == [(1,), (0,), (1,)]


def test_add_lags(con):
    features.add_lags(con)
    assert row(con, "lagged", "lag_1h", 170) == 169
    assert row(con, "lagged", "lag_24h", 170) == 146
    assert row(con, "lagged", "lag_168h", 170) == 2
    assert row(con, "lagged", "lag_1h", 0) is None


def test_add_rolling_uses_only_past(con):
    features.add_lags(con)
    features.add_rolling(con)
    assert row(con, "rolled", "roll_mean_24h", 24) == 11.5
    assert row(con, "rolled", "roll_mean_24h", 0) is None


def test_add_calendar_flags_holiday(con):
    features.add_lags(con)
    features.add_rolling(con)
    features.add_calendar(con)
    assert row(con, "features", "is_holiday", 72) is True  # 25 Dec
    assert row(con, "features", "is_holiday", 0) is False
    assert row(con, "features", "day_of_week", 0) == 1