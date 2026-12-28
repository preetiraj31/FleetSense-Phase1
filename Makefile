.PHONY: install lint test dashboard quality features baseline

install:
	pip install -r requirements.txt

lint:
	ruff check .

test:
	pytest tests/

dashboard:
	streamlit run dashboard.py

RAW ?= data/warehouse/yellow_tripdata_*.parquet
START ?= 2025-09-01
END ?= 2026-09-01

quality:
	python -m src.quality --source "$(RAW)" --start $(START) --end $(END)

features: quality
	python -m src.features --parquet data/clean/trips.parquet --start $(START) --end $(END)

baseline:
	python -m src.baseline

airport:
	python -m src.airport_eval

serving:
	python -m src.serving

api:
	uvicorn api:app --reload
