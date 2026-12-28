"""Client question: airport hourly forecasts, with holiday weeks scored separately."""

from pathlib import Path

import duckdb
import pandas as pd

from src.tracking import data_version, log_run
from src.train import FEATURES, ORIGINS, lightgbm_forecast, score, split

AIRPORTS = {1: "Newark", 132: "JFK", 138: "LaGuardia"}
# Mondays of weeks with Thanksgiving, Christmas, New Year and Independence Day.
HOLIDAY_ORIGINS = pd.to_datetime(["2025-11-24", "2025-12-22", "2025-12-29", "2026-06-29"])


def evaluate(df, saved):
    """Forecast each week from data before it, then score the airport zones."""
    weeks = [("holiday", o) for o in HOLIDAY_ORIGINS] + [("normal", o) for o in ORIGINS]
    parts = []
    for week_type, origin in weeks:
        train, test = split(df, origin)
        if train.empty or test.empty:
            raise ValueError(f"No data around {origin.date()}")
        out = test.assign(
            week_type=week_type,
            seasonal_naive=test.lag_168h,
            lightgbm=lightgbm_forecast(train, test, saved),
        )
        parts.append(out[out.zone_id.isin(AIRPORTS)])
    return pd.concat(parts)


def summarise(preds):
    rows = []
    for (week_type, zone), g in preds.groupby(["week_type", "zone_id"]):
        model, base = score(g, "lightgbm"), score(g, "seasonal_naive")
        rows.append({
            "week_type": week_type, "airport": AIRPORTS[zone], "rows": len(g),
            "actual_mean": g.pickups.mean(),
            "lightgbm_mae": model["mae"], "baseline_mae": base["mae"],
            "lightgbm_wape": model["wape"], "baseline_wape": base["wape"],
            "beats_baseline": bool(model["mae"] < base["mae"]),
        })
    return pd.DataFrame(rows).round(3)


def main():
    con = duckdb.connect("data/features.duckdb", read_only=True)
    # lag_168h only: keeps enough history before the November holiday week.
    df = con.execute("SELECT * FROM features WHERE lag_168h IS NOT NULL").df()
    saved = {}
    table = summarise(evaluate(df, saved))

    Path("reports").mkdir(exist_ok=True)
    text = "# Airport forecast: holiday and normal weeks\n\n```\n"
    text += table.to_string(index=False) + "\n```\n"
    Path("reports/airport_holiday.md").write_text(text, encoding="utf-8")

    metrics = [
        (f"{m}_{r.week_type}_{r.airport}", getattr(r, m), 0)
        for r in table.itertuples() for m in ("lightgbm_mae", "baseline_mae")
    ]
    params = {"features": ", ".join(FEATURES),
              "holiday_origins": ", ".join(str(o.date()) for o in HOLIDAY_ORIGINS)}
    log_run("airport_lightgbm", params, data_version(df), metrics, saved)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
