"""One command: download missing raw files and rebuild every Phase 2 result."""

import subprocess
import sys
from pathlib import Path
from urllib.request import urlretrieve

import pandas as pd

URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/{}"
RAW = Path("data/raw")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for month in pd.period_range("2025-09", "2026-08", freq="M"):
        name = f"yellow_tripdata_{month}.parquet"
        if not (RAW / name).exists():
            print("downloading", name)
            urlretrieve(URL.format(name), RAW / f"{name}.part")
            (RAW / f"{name}.part").rename(RAW / name)

    window = ["--start", "2025-09-01", "--end", "2026-09-01"]
    steps = [
        ["src.quality", "--source", str(RAW / "yellow_tripdata_*.parquet"), *window],
        ["src.features", "--parquet", "data/clean/trips.parquet", *window],
        ["src.baseline"], ["src.train"], ["src.report"], ["src.airport_eval"], ["src.serving"],
    ]
    for step in steps:
        subprocess.run([sys.executable, "-m", *step], check=True)


if __name__ == "__main__":
    main()
