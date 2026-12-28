"""Score the seasonal-naive forecast on the rolling-origin folds, as one MLflow run."""

import duckdb

from src.tracking import data_version, log_run
from src.train import ORIGINS, score, split


def evaluate(df):
    """Forecast = pickups in the same zone, same hour, one week earlier."""
    results = []
    for fold, origin in enumerate(ORIGINS, start=1):
        _, test = split(df, origin)
        if test.empty:
            raise ValueError(f"No data for fold {fold}")
        test = test.assign(seasonal_naive=test.lag_168h)
        results.append({"fold": fold, "rows": len(test), **score(test, "seasonal_naive")})
    return results


def main():
    con = duckdb.connect("data/features.duckdb", read_only=True)
    # Same filter as train.py, so baseline and models use the same rows.
    df = con.execute("SELECT * FROM features WHERE lag_336h IS NOT NULL").df()
    results = evaluate(df)

    metrics = []
    for r in results:
        metrics += [("mae", r["mae"], r["fold"]), ("wape", r["wape"], r["fold"])]
        print(f"fold {r['fold']}: MAE {r['mae']:.3f}  WAPE {r['wape']:.3f}")
    for name in ("mae", "wape"):
        metrics.append((f"mean_{name}", sum(r[name] for r in results) / len(results), 0))
    log_run(
        "seasonal_naive",
        {"lag_hours": 168, "origins": ", ".join(str(o.date()) for o in ORIGINS)},
        data_version(df), metrics,
        {"rule.txt": "forecast(zone, t) = pickups(zone, t - 168 hours)"},
    )


if __name__ == "__main__":
    main()
