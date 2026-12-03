from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "warehouse" / "fleetsense.duckdb"
OUTPUT = ROOT / "data" / "exports" / "week3"

# Analysis period from your Week 2 load. The end date is exclusive.
START = "2025-09-01"
END = "2026-09-01"

METRICS_SQL = """
WITH eligible AS (
    SELECT
        CAST(r.tpep_pickup_datetime AS DATE) AS pickup_date,
        z.zone_id,
        z.zone_name,
        z.borough,
        z.is_airport,
        r.fare_amount,
        r.total_amount,
        COALESCE(r.tolls_amount, 0) AS tolls,
        COALESCE(r.extra, 0)
            + COALESCE(r.improvement_surcharge, 0)
            + COALESCE(r.congestion_surcharge, 0)
            + COALESCE(r.Airport_fee, 0)
            + COALESCE(r.cbd_congestion_fee, 0) AS surcharges,
        DATE_DIFF(
            'second', r.tpep_pickup_datetime, r.tpep_dropoff_datetime
        ) / 60.0 AS trip_minutes
    FROM raw_trips AS r
    JOIN dim_zones AS z ON r.PULocationID = z.zone_id
    WHERE r.tpep_pickup_datetime >= CAST(? AS DATE)
      AND r.tpep_pickup_datetime < CAST(? AS DATE)
      AND r.tpep_dropoff_datetime >= r.tpep_pickup_datetime
      AND r.fare_amount >= 0
      AND r.total_amount >= 0
      AND z.zone_id NOT IN (264, 265)
)
SELECT
    zone_id,
    zone_name,
    borough,
    is_airport,
    COUNT(*) AS trips,
    ROUND(SUM(total_amount), 2) AS revenue_including_charges_usd,
    ROUND(SUM(total_amount - tolls - surcharges), 2)
        AS revenue_excluding_charges_usd,
    ROUND(SUM(tolls), 2) AS tolls_usd,
    ROUND(SUM(surcharges), 2) AS surcharges_usd,
    ROUND(SUM(fare_amount), 2) AS fare_sum_usd,
    ROUND(AVG(fare_amount), 2) AS average_fare_usd,
    ROUND(SUM(trip_minutes), 2) AS total_trip_minutes,
    ROUND(AVG(trip_minutes), 2) AS average_duration_minutes,
    ROUND(
        SUM(trip_minutes) /
        (24.0 * DATE_DIFF('day', CAST(? AS DATE), CAST(? AS DATE))),
        2
    ) AS occupied_minutes_per_calendar_hour
FROM eligible
GROUP BY zone_id, zone_name, borough, is_airport
ORDER BY trips DESC, zone_id
"""
# Reuse the eligibility and charge definitions from the existing query.
# Split at the outer SELECT, after the eligible CTE closes.

ELIGIBLE_SQL, separator, _ = METRICS_SQL.partition("\n)\nSELECT")
if not separator:
    raise ValueError("Could not locate the eligible CTE in METRICS_SQL.")

DAILY_SQL = ELIGIBLE_SQL + """
)
SELECT
    pickup_date,
    zone_id,
    zone_name,
    is_airport,
    COUNT(*) AS trips,
    SUM(fare_amount) AS fare_sum_usd,
    SUM(trip_minutes) AS total_trip_minutes,
    SUM(total_amount) AS revenue_including_charges_usd,
    SUM(total_amount - tolls - surcharges) AS revenue_excluding_charges_usd,
    SUM(tolls) AS tolls_usd,
    SUM(surcharges) AS surcharges_usd
FROM eligible
GROUP BY pickup_date, zone_id, zone_name, is_airport
ORDER BY pickup_date, zone_id
"""

def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    # Reuse the eligible trips defined in METRICS_SQL.
    eligible_sql, separator, _ = METRICS_SQL.partition("\n)\nSELECT")
    if not separator:
        raise ValueError(
            "Could not locate the end of WITH eligible in METRICS_SQL. "
            "Check that its closing ) and the outer SELECT are on separate lines."
        )

    daily_sql = eligible_sql + """
    )
    SELECT
        pickup_date,
        zone_id,
        zone_name,
        is_airport,
        COUNT(*) AS trips,
        SUM(fare_amount) AS fare_sum_usd,
        SUM(trip_minutes) AS total_trip_minutes,
        SUM(total_amount) AS revenue_including_charges_usd,
        SUM(total_amount - tolls - surcharges) AS revenue_excluding_charges_usd,
        SUM(tolls) AS tolls_usd,
        SUM(surcharges) AS surcharges_usd
    FROM eligible
    GROUP BY pickup_date, zone_id, zone_name, is_airport
    """

    with duckdb.connect(str(DATABASE), read_only=True) as db:
        annual = db.execute(
            METRICS_SQL, [START, END, START, END]
        ).fetchdf()

        if annual.empty:
            raise ValueError("No eligible trips found for the reporting period.")

        # This temporary table exists only for this connection.
        db.execute(
            "CREATE TEMP TABLE daily_metrics AS " + daily_sql,
            [START, END],
        )

        for label, flag in (("airport", True), ("city", False)):
            rows = annual.loc[annual["is_airport"] == flag]
            annual_trips = int(rows["trips"].sum())

            daily_result = db.execute("""
            SELECT COUNT(*), COALESCE(SUM(trips), 0)
            FROM daily_metrics
            WHERE is_airport = ?
            """, [flag]).fetchone()
            if daily_result is None:
                raise ValueError(f"{label.upper()}: daily metrics query returned no result.")
            daily_count, daily_trips = daily_result

            if daily_count == 0 or int(daily_trips) != annual_trips:
                raise ValueError(
                    f"{label.upper()}: daily total {daily_trips} "
                    f"does not match annual total {annual_trips}, "
                    f"or the daily export is empty."
                )

            csv_path = OUTPUT / f"{label}_zone_metrics.csv"
            rows.to_csv(csv_path, index=False)

            parquet_path = OUTPUT / f"{label}_daily_zone_metrics.parquet"
            sql_path = parquet_path.as_posix().replace("'", "''")
            desk_flag = "TRUE" if flag else "FALSE"

            db.execute(f"""
                COPY (
                    SELECT *
                    FROM daily_metrics
                    WHERE is_airport = {desk_flag}
                    ORDER BY pickup_date, zone_id
                ) TO '{sql_path}' (FORMAT PARQUET)
            """)

            print(f"{label.upper()}: {annual_trips:,} trips reconciled")
            print(f"  Annual CSV: {csv_path}")
            print(f"  Daily Parquet: {parquet_path} ({daily_count:,} date-zone rows)")


if __name__ == "__main__":
    main()