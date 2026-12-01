# docker-environment Specification

## Purpose
TBD - created by archiving change t11-docker-with-uv-pyproject-dockerfile-and. Update Purpose after archive.

## Requirements

### Requirement: T11 Docker with uv: pyproject, Dockerfile and docker-compose
The project SHALL deliver T11 (issue #11): Docker with uv: pyproject, Dockerfile and docker-compose.

#### Scenario: T11 acceptance criteria are met
- WHEN T11 is reviewed against its acceptance criteria
- THEN `docker compose up db` starts MySQL and becomes healthy
- AND `docker compose up dashboard` serves Streamlit on http://localhost:8501
- AND `docker compose run etl` runs `main.py`
- AND Both teammates verified it on their machine
- AND Docker usage documented in README
