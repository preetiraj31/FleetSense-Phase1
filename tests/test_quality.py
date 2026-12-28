import duckdb

from src import quality


def test_bad_rows_are_quarantined_with_reason(tmp_path):
    source = tmp_path / "raw.parquet"
    duckdb.connect().execute(f"""
        COPY (
            SELECT * FROM (VALUES
              (TIMESTAMP '2025-12-01 01:00', TIMESTAMP '2025-12-01 01:10', 1, 2.0, 10.0, 12.0),
              (TIMESTAMP '2025-12-01 01:00', TIMESTAMP '2025-12-01 00:50', 1, 2.0, 10.0, 12.0),
              (TIMESTAMP '2025-12-01 01:00', TIMESTAMP '2025-12-01 01:10', 999, 2.0, 10.0, 12.0),
              (TIMESTAMP '2020-01-01 01:00', TIMESTAMP '2020-01-01 01:10', 1, 2.0, 10.0, 12.0),
              (TIMESTAMP '2025-12-01 01:00', TIMESTAMP '2025-12-01 01:10', 1, 2.0, -5.0, -6.0)
            ) AS t(tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID,
                   trip_distance, fare_amount, total_amount)
        ) TO '{source}' (FORMAT PARQUET)
    """)
    clean, bad = tmp_path / "clean.parquet", tmp_path / "bad.parquet"

    counts = quality.run_checks(str(source), clean, bad, "2025-09-01", "2026-09-01")

    assert counts == {"rows_in": 5, "rows_out": 1, "rows_quarantined": 4}
    reasons = duckdb.connect().execute(f"SELECT reason FROM '{bad}'").fetchall()
    assert {r[0] for r in reasons} == {
        "dropoff before pickup", "unknown pickup zone",
        "pickup outside data window", "negative amount",
    }
