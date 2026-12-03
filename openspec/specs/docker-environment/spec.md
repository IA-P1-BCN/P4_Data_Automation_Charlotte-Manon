# docker-environment Specification

## Purpose
Run the whole project in Docker with identical versions for everyone, with dependencies managed by uv.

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

### Requirement: Local ports, Docker database settings and one image
`docker-compose.yml` SHALL publish the MySQL and dashboard ports on `127.0.0.1` only, SHALL set `DB_HOST=db` and `DB_PORT=3306` in the `environment` of the `etl` service (so it wins over `.env`, which keeps the host values), and SHALL give the `etl` and `dashboard` services the same `image:` name so one image is built.

#### Scenario: ETL inside Docker with host values in .env
- **WHEN** `.env` has `DB_HOST=localhost` and `DB_PORT=3307`
- **THEN** `docker compose run --rm etl` still reaches the `db` service

#### Scenario: Ports not exposed to the network
- **WHEN** `docker compose ps` lists the published ports
- **THEN** 3307 and 8501 are bound to `127.0.0.1`
