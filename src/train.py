"""Compare seasonal-naive, LightGBM and Holt-Winters on 3 rolling-origin folds."""

import duckdb
import lightgbm as lgb
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from src.tracking import SEED, data_version, log_run

HORIZON = pd.Timedelta(hours=168)
ORIGINS = pd.to_datetime(["2026-08-11", "2026-08-18", "2026-08-25"])
FEATURES = [
    "zone_id", "lag_168h", "lag_336h", "roll_mean_24h", "roll_mean_168h",
    "hour_of_day", "day_of_week", "month", "is_weekend", "is_holiday",
]


def split(df, origin):
    """Train on the past only; test on the 168 hours from the origin."""
    train = df[df.hour_ts < origin]
    test = df[(df.hour_ts >= origin) & (df.hour_ts < origin + HORIZON)]
    return train, test


def lightgbm_forecast(train, test, saved):
    model = lgb.LGBMRegressor(
        objective="poisson", n_estimators=300, learning_rate=0.05,
        random_state=SEED, verbose=-1,
    )
    model.fit(train[FEATURES], train.pickups, categorical_feature=["zone_id"])
    saved[f"lightgbm_{test.hour_ts.min():%Y%m%d}.txt"] = model.booster_.model_to_string()
    return model.predict(test[FEATURES])


def holt_winters_forecast(train, test, zones, saved):
    """One weekly-seasonal model per zone, fitted on the last 8 weeks."""
    preds = pd.Series(float("nan"), index=test.index)
    for zone in zones:
        history = train[train.zone_id == zone].sort_values("hour_ts").pickups.tail(8 * 168)
        fit = ExponentialSmoothing(
            history.to_numpy(dtype=float), seasonal="add", seasonal_periods=168,
        ).fit()
        name = f"holt_winters_{test.hour_ts.min():%Y%m%d}_zone{zone}.txt"
        saved[name] = str(fit.params)
        rows = test[test.zone_id == zone].sort_values("hour_ts")
        preds.loc[rows.index] = fit.forecast(len(rows)).clip(min=0)
    return preds


def score(data, column):
    error = (data.pickups - data[column]).abs()
    return {"mae": error.mean(), "wape": error.sum() / data.pickups.sum()}


def main():
    con = duckdb.connect("data/features.duckdb", read_only=True)
    df = con.execute("SELECT * FROM features WHERE lag_336h IS NOT NULL").df()
    before = df[df.hour_ts < ORIGINS[0]]
    top_zones = before.groupby("zone_id").pickups.sum().nlargest(10).index.tolist()

    predictions, results = [], []
    lgb_files, hw_files = {}, {}
    for fold, origin in enumerate(ORIGINS, start=1):
        train, test = split(df, origin)
        assert len(train) and len(test), f"No data for fold {fold}"
        out = test.copy()
        out["fold"] = fold
        out["seasonal_naive"] = test.lag_168h
        out["lightgbm"] = lightgbm_forecast(train, test, lgb_files)
        out["holt_winters"] = holt_winters_forecast(train, test, top_zones, hw_files)
        predictions.append(out)

        top = out[out.zone_id.isin(top_zones)]
        for scope, data, models in [
            ("all zones", out, ["seasonal_naive", "lightgbm"]),
            ("top 10 zones", top, ["seasonal_naive", "lightgbm", "holt_winters"]),
        ]:
            for name in models:
                results.append({"fold": fold, "scope": scope, "model": name, **score(data, name)})
        print(f"fold {fold} done")

    pd.concat(predictions).to_parquet("data/predictions.parquet", index=False)
    table = pd.DataFrame(results)
    table.to_csv("data/model_results.csv", index=False)
    version = data_version(df)
    origins = ", ".join(str(o.date()) for o in ORIGINS)
    for name, params, files in [
        ("lightgbm", {"objective": "poisson", "n_estimators": 300,
                      "learning_rate": 0.05, "features": ", ".join(FEATURES)}, lgb_files),
        ("holt_winters", {"seasonal_periods": 168, "history_weeks": 8,
                          "zones": str(top_zones)}, hw_files),
    ]:
        rows = table[table.model == name]
        metrics = [
            (f"{metric}_{r.scope.replace(' ', '_')}", getattr(r, metric), r.fold)
            for r in rows.itertuples() for metric in ("mae", "wape")
        ]
        log_run(name, {"origins": origins, **params}, version, metrics, files)

    print(table.groupby(["scope", "model"])[["mae", "wape"]].mean().round(3))


if __name__ == "__main__":
    main()