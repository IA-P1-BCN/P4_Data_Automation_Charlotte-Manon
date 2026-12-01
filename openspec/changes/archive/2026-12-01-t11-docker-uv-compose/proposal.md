## Why

Same versions on both machines; no local MySQL or Python install needed. Manon needs this to run the dashboard in the same environment.

## What Changes

Manage dependencies with uv (no pip): `pyproject.toml` + committed `uv.lock` pin every version (pandas, sqlalchemy, mysql-connector-python, python-dotenv, streamlit, plotly). One `Dockerfile` (Python 3.12-slim, `uv sync --frozen`) used by ETL and dashboard. `docker-compose.yml` with 3 services: `db` (MySQL 8, volume + healthcheck), `etl` (runs `python main.py`, waits for healthy `db`, writes to `output/` via volume), `dashboard` (Streamlit on 8501, reads `output/`).

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `docker-environment`: adds the requirement of T11 (US #6)

## Impact

- Issue: #11 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #6
- Depends on: none
- Assignee: @Charlottedoulcet
