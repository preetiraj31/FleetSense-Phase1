"""One MLflow run per model, with the same details every time."""

import hashlib
import tempfile
from pathlib import Path

import mlflow
import pandas as pd

SEED = 42


def data_version(df):
    """Fingerprint of the feature table: changes when the data changes."""
    cols = df[["zone_id", "hour_ts", "pickups"]].sort_values(["zone_id", "hour_ts"])
    hashes = pd.util.hash_pandas_object(cols, index=False).to_numpy()
    return {
        "data_hash": hashlib.sha256(hashes.tobytes()).hexdigest()[:12],
        "feature_rows": len(df),
        "data_start": str(df.hour_ts.min()),
        "data_end": str(df.hour_ts.max()),
    }


def log_run(name, params, version, metrics, artefacts):
    """metrics: (name, value, step) tuples. artefacts: {file name: text}."""
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("fleetsense-forecast")
    with mlflow.start_run(run_name=name):
        mlflow.log_params({"model": name, "seed": SEED, **version, **params})
        for metric, value, step in metrics:
            mlflow.log_metric(metric, value, step=step)
        with tempfile.TemporaryDirectory() as folder:
            for file_name, text in artefacts.items():
                Path(folder, file_name).write_text(text, encoding="utf-8")
            mlflow.log_artifacts(folder, artifact_path="model")
