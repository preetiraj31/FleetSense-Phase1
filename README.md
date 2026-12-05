# FleetSense Phase 1 - Data Foundation and Operations Analytics

## Project Overview

FleetSense is a data analytics project developed for MetroCab, a fictional taxi fleet operator in New York City. The objective is to build a reliable analytics platform that transforms NYC TLC Yellow Taxi trip data into operational insights through a data warehouse and interactive dashboard.

The project includes data ingestion, validation, warehouse modeling, metric generation, exploratory analysis, and a Streamlit operations dashboard.

---

## Business Problem

MetroCab needs visibility into taxi demand patterns across NYC zones in order to:

- Identify high-demand locations
- Improve vehicle allocation
- Monitor operational performance
- Support data-driven decision making

---

## Project Features

### Data Engineering
- Ingestion of NYC TLC Yellow Taxi trip data
- Data validation and quality checks
- Incremental loading process
- DuckDB analytical warehouse

### Data Modeling
- Fact Trips table
- Zone dimension
- Calendar dimension
- Hourly demand table

### Analytics
- Zone-wise demand analysis
- Airport demand analysis
- Daily and hourly metrics
- KPI calculations

### Dashboard
- Built with Streamlit
- Date filtering
- Zone filtering
- Ranked demand tables
- Operational insights and metrics

---

## Technology Stack

- Python
- SQL
- DuckDB
- Streamlit
- Pandas
- Parquet
- Git & GitHub
- GitHub Actions CI

---

## Repository Structure

```text
FleetSense-Phase1
│
├── Docs/
├── sql/
├── src/
├── dashboard.py
├── build_db.py
├── build_tables.py
├── check_db.py
├── queries.sql
├── requirements.txt
└── README.md
```

---

## How to Run

### Clone Repository

```bash
git clone https://github.com/preetiraj31/FleetSense-Phase1.git
cd FleetSense-Phase1
```

### Create Virtual Environment

```bash
python -m venv .venv
```

### Activate Environment

Windows:

```bash
.venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Dashboard

```bash
streamlit run dashboard.py
```

---

## Key Deliverables

- Data Warehouse Design
- Data Validation Framework
- Metric Definitions
- Exploratory Data Analysis
- Operations Dashboard
- CI/CD Workflow
- Technical Documentation

---

## Team Collaboration

The project was developed using:

- Feature Branch Workflow
- Pull Requests
- Code Reviews
- GitHub Actions CI
- Team-based Development

---

## Contributors

- Preeti Raj
- Nasapu Pavan Kumar
- Vishnu murthy
- Kumkumagunta Umamaheswari

---

## Internship Project

Developed as part of the LogicVeda Technologies Data Science & Analytics Internship Program.
