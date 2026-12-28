import importlib
import json

import pandas as pd
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    hours = pd.date_range("2026-09-01", periods=168, freq="h")
    hourly = pd.concat(
        [pd.DataFrame({"zone_id": z, "hour_ts": hours, "lightgbm": z}) for z in range(1, 13)])
    hourly.to_csv(tmp_path / "hourly.csv", index=False)
    pd.DataFrame({"zone_id": range(1, 13), "shift_start": hours[0], "lightgbm": range(1, 13),
                  "lower": 0, "upper": 20}).to_csv(tmp_path / "shifts.csv", index=False)
    (tmp_path / "info.json").write_text(json.dumps({"model_version": "test"}))
    monkeypatch.setenv("SERVING_DIR", str(tmp_path))
    import api
    return TestClient(importlib.reload(api).app)


def test_forecast_returns_seven_days(client):
    assert len(client.get("/forecast?zone_id=1").json()["forecast"]) == 168


def test_bad_input(client):
    assert client.get("/forecast?zone_id=999").status_code == 404
    assert client.get("/forecast?zone_id=1&start=abc").status_code == 422


def test_top_zones_are_ranked(client):
    zones = client.get("/top-zones").json()["zones"]
    assert [z["zone_id"] for z in zones] == list(range(12, 2, -1))
