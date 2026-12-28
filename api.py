"""FleetSense forecast API. Forecasts are prepared by `python -m src.serving`."""

import json
import os
from datetime import datetime
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException

folder = Path(os.getenv("SERVING_DIR", "artifacts/serving"))
# Loaded once at startup, so each request is fast.
info = json.loads((folder / "info.json").read_text(encoding="utf-8"))
hourly = pd.read_csv(folder / "hourly.csv", parse_dates=["hour_ts"])
shifts = pd.read_csv(folder / "shifts.csv", parse_dates=["shift_start"])
by_zone = {z: g.sort_values("hour_ts") for z, g in hourly.groupby("zone_id")}

app = FastAPI(title="FleetSense forecast API", version=info["model_version"])


def check_zone(zone_id):
    if zone_id not in by_zone:
        raise HTTPException(404, f"Unknown zone_id {zone_id}")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/version")
def version():
    return info


@app.get("/forecast")
def forecast(zone_id: int, start: datetime | None = None):
    check_zone(zone_id)
    rows = by_zone[zone_id]
    if start:
        rows = rows[rows.hour_ts >= start.replace(tzinfo=None)]
    if rows.empty:
        raise HTTPException(404, "No forecast from that start time")
    return {
        "zone_id": zone_id,
        "model_version": info["model_version"],
        "forecast": [{"hour": r.hour_ts.isoformat(), "pickups": r.lightgbm}
                     for r in rows.itertuples()],
    }


@app.get("/shifts")
def shift_forecast(zone_id: int):
    check_zone(zone_id)
    rows = shifts[shifts.zone_id == zone_id]
    return [{"shift_start": r.shift_start.isoformat(), "pickups": r.lightgbm,
             "lower": r.lower, "upper": r.upper} for r in rows.itertuples()]


@app.get("/top-zones")
def top_zones(shift_start: datetime | None = None):
    """Ten busiest zones in a four-hour shift (default: the first forecast shift)."""
    when = shift_start.replace(tzinfo=None) if shift_start else shifts.shift_start.min()
    rows = shifts[shifts.shift_start == when].nlargest(10, "lightgbm")
    if rows.empty:
        raise HTTPException(404, "shift_start must be a forecast shift, e.g. 00:00 or 04:00")
    return {"shift_start": when.isoformat(), "zones": [
        {"rank": i, "zone_id": int(r.zone_id), "pickups": r.lightgbm}
        for i, r in enumerate(rows.itertuples(), start=1)]}
