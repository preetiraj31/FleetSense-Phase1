.PHONY: install lint test dashboard features

install:
	pip install -r requirements.txt

lint:
	ruff check .

test:
	pytest tests/

dashboard:
	streamlit run dashboard.py

features:
		python -m src.features --parquet "data/warehouse/yellow_tripdata_*.parquet" --start 2025-09-01 --end 2026-09-01