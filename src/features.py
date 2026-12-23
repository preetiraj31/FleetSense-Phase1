import argparse

import duckdb
import holidays


def hourly_demand(con, parquet, start, end):
    """One row per zone and hour; hours without trips get 0."""
    con.execute(
        """
        CREATE OR REPLACE TABLE demand AS
        WITH trips AS (
            SELECT PULocationID AS zone_id,
                   date_trunc('hour', tpep_pickup_datetime) AS hour_ts,
                   count(*) AS pickups
            FROM read_parquet($parquet)
            WHERE tpep_pickup_datetime >= CAST($start AS TIMESTAMP)
              AND tpep_pickup_datetime < CAST($end AS TIMESTAMP)
            GROUP BY ALL
        ),
        hours AS (
            SELECT unnest(generate_series(
                CAST($start AS TIMESTAMP),
                CAST($end AS TIMESTAMP) - INTERVAL 1 HOUR,
                INTERVAL 1 HOUR)) AS hour_ts
        ),
        zones AS (SELECT DISTINCT zone_id FROM trips)
        SELECT zone_id, hour_ts, coalesce(pickups, 0) AS pickups
        FROM zones CROSS JOIN hours
        LEFT JOIN trips USING (zone_id, hour_ts)
        """,
        {"parquet": parquet, "start": start, "end": end},
    )


def add_lags(con):
    # Forecasts go up to 168 hours ahead, so every lag is at least 168 hours.
    con.execute("""
        CREATE OR REPLACE TABLE lagged AS
        SELECT *,
               lag(pickups, 168) OVER w AS lag_168h,
               lag(pickups, 336) OVER w AS lag_336h
        FROM demand
        WINDOW w AS (PARTITION BY zone_id ORDER BY hour_ts)
    """)


def add_rolling(con):
    # Both windows end 168 hours before the target hour.
    con.execute("""
        CREATE OR REPLACE TABLE rolled AS
        SELECT *,
               avg(pickups) OVER (PARTITION BY zone_id ORDER BY hour_ts
                   ROWS BETWEEN 191 PRECEDING AND 168 PRECEDING) AS roll_mean_24h,
               avg(pickups) OVER (PARTITION BY zone_id ORDER BY hour_ts
                   ROWS BETWEEN 335 PRECEDING AND 168 PRECEDING) AS roll_mean_168h
        FROM lagged
    """)


def add_calendar(con):
    years = [r[0] for r in con.execute("SELECT DISTINCT year(hour_ts) FROM rolled").fetchall()]
    days = sorted(holidays.US(subdiv="NY", years=years))
    con.execute("CREATE OR REPLACE TABLE holiday_dates (d DATE)")
    con.executemany("INSERT INTO holiday_dates VALUES (?)", [[d] for d in days])
    con.execute("""
        CREATE OR REPLACE TABLE features AS
        SELECT r.*,
               hour(hour_ts) AS hour_of_day,
               isodow(hour_ts) AS day_of_week,
               month(hour_ts) AS month,
               isodow(hour_ts) >= 6 AS is_weekend,
               CAST(hour_ts AS DATE) IN (SELECT d FROM holiday_dates) AS is_holiday
        FROM rolled r
        ORDER BY zone_id, hour_ts
    """)


def build(con, parquet, start, end):
    hourly_demand(con, parquet, start, end)
    add_lags(con)
    add_rolling(con)
    add_calendar(con)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--parquet", default="data/raw/*.parquet")
    p.add_argument("--db", default="data/features.duckdb")
    p.add_argument("--start", required=True)
    p.add_argument("--end", required=True)
    a = p.parse_args()
    con = duckdb.connect(a.db)
    build(con, a.parquet, a.start, a.end)
    print("feature rows:", con.execute("SELECT count(*) FROM features").fetchone()[0])