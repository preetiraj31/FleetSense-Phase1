"""Check raw trips before features; quarantine bad rows with a reason."""

import argparse
import logging
from pathlib import Path

import duckdb

log = logging.getLogger("quality")

# The first rule a row fails is recorded as its reason.
REASON = """
    CASE
        WHEN tpep_pickup_datetime IS NULL THEN 'missing pickup time'
        WHEN tpep_dropoff_datetime IS NULL THEN 'missing dropoff time'
        WHEN PULocationID IS NULL THEN 'missing pickup zone'
        WHEN PULocationID NOT BETWEEN 1 AND 265 THEN 'unknown pickup zone'
        WHEN tpep_pickup_datetime < CAST($start AS TIMESTAMP)
          OR tpep_pickup_datetime >= CAST($end AS TIMESTAMP) THEN 'pickup outside data window'
        WHEN tpep_dropoff_datetime < tpep_pickup_datetime THEN 'dropoff before pickup'
        WHEN trip_distance < 0 THEN 'negative distance'
        WHEN fare_amount < 0 OR total_amount < 0 THEN 'negative amount'
    END
"""


def run_checks(source, clean, quarantine, start, end):
    """Split source into clean and quarantined files and return the counts."""
    for path in (clean, quarantine):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.read_parquet(source, union_by_name=True).create_view("raw")
    params = {"start": start, "end": end}
    checked = f"SELECT *, {REASON} AS reason FROM raw"

    con.execute(
        f"COPY (SELECT * EXCLUDE (reason) FROM ({checked}) WHERE reason IS NULL) "
        f"TO '{clean}' (FORMAT PARQUET)",
        params,
    )
    con.execute(
        f"COPY (SELECT * FROM ({checked}) WHERE reason IS NOT NULL) "
        f"TO '{quarantine}' (FORMAT PARQUET)",
        params,
    )

    def count(path):
        return con.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()[0]

    counts = {
        "rows_in": con.execute("SELECT count(*) FROM raw").fetchone()[0],
        "rows_out": count(clean),
        "rows_quarantined": count(quarantine),
    }
    # Nothing may disappear silently.
    if counts["rows_in"] != counts["rows_out"] + counts["rows_quarantined"]:
        raise RuntimeError(f"Row counts do not add up: {counts}")

    log.info("rows in: %(rows_in)s | rows out: %(rows_out)s | "
             "quarantined: %(rows_quarantined)s", counts)
    for reason, n in con.execute(
        "SELECT reason, count(*) FROM read_parquet(?) GROUP BY 1 ORDER BY 2 DESC",
        [str(quarantine)],
    ).fetchall():
        log.info("  %s: %s", reason, n)
    return counts


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", default="data/raw/yellow_tripdata_*.parquet")
    p.add_argument("--clean", default="data/clean/trips.parquet")
    p.add_argument("--quarantine", default="data/quarantine/trips.parquet")
    p.add_argument("--start", required=True)
    p.add_argument("--end", required=True)
    a = p.parse_args()
    Path("logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler("logs/quality.log")],
    )
    run_checks(a.source, a.clean, a.quarantine, a.start, a.end)


if __name__ == "__main__":
    main()
