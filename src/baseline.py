"""Score the seasonal-naive forecast on the rolling-origin folds, as one MLflow run."""

import duckdb
import mlflow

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

    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("fleetsense-forecast")
    with mlflow.start_run(run_name="seasonal_naive"):
        mlflow.log_params({
            "model": "seasonal_naive",
            "lag_hours": 168,
            "folds": len(ORIGINS),
            "origins": ", ".join(str(o.date()) for o in ORIGINS),
            "feature_rows": len(df),
            "data_end": str(df.hour_ts.max()),
        })
        for r in results:
            mlflow.log_metric("mae", r["mae"], step=r["fold"])
            mlflow.log_metric("wape", r["wape"], step=r["fold"])
            print(f"fold {r['fold']}: MAE {r['mae']:.3f}  WAPE {r['wape']:.3f}")
        for name in ("mae", "wape"):
            mlflow.log_metric(f"mean_{name}", sum(r[name] for r in results) / len(results))


if __name__ == "__main__":
    main()
