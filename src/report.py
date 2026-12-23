"""Error by model: overall, by zone group and by hour band."""

from pathlib import Path

import numpy as np
import pandas as pd

AIRPORTS = [1, 132, 138]  # Newark, JFK, LaGuardia
MODELS = ["lightgbm", "holt_winters"]


def add_segments(df):
    top = df.holt_winters.notna()  # Holt-Winters ran on the top 10 zones only
    df["zone_group"] = np.select(
        [df.zone_id.isin(AIRPORTS), top], ["airport", "busy city"], "other city")
    df["hour_band"] = pd.cut(
        df.hour_of_day, [-1, 5, 9, 15, 19, 23],
        labels=["00-05", "06-09", "10-15", "16-19", "20-23"]).astype(str)
    df["overall"] = "all"
    return df


def build_report(df):
    rows = []
    for model in MODELS:
        # Model and baseline are scored on exactly the same rows.
        scored = df[df[model].notna()]
        for segment in ["overall", "zone_group", "hour_band"]:
            for value, g in scored.groupby(segment):
                total = g.pickups.sum()
                error = (g.pickups - g[model]).abs()
                base = (g.pickups - g.seasonal_naive).abs()
                rows.append({
                    "model": model, "segment": segment, "value": value,
                    "mae": error.mean(), "baseline_mae": base.mean(),
                    "wape": error.sum() / total, "baseline_wape": base.sum() / total,
                    "loses_to_baseline": bool(error.sum() > base.sum()),
                })
    return pd.DataFrame(rows).round(3)


def main():
    df = add_segments(pd.read_parquet("data/predictions.parquet"))
    report = build_report(df)
    Path("reports").mkdir(exist_ok=True)
    report.to_csv("reports/error_report.csv", index=False)
    lost = report[report.loses_to_baseline]
    lines = [f"- {r.model}: {r.segment} = {r.value}" for r in lost.itertuples()]
    text = ["# Forecast error report", "", "## Where a model loses to seasonal-naive", ""]
    text += lines or ["No segment."]
    text += ["", "## All results", "", "```", report.to_string(index=False), "```", ""]
    Path("reports/error_report.md").write_text("\n".join(text), encoding="utf-8")
    print(report.to_string(index=False))


if __name__ == "__main__":
    main()