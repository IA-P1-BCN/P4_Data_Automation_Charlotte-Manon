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

### Requirement: Watcher service
`docker-compose.yml` SHALL define a `watcher` service in the profile `tools`, using the image `p4-olist`, running `python -m scripts.watch_inputs`. It SHALL start only when the `db` service is healthy, SHALL use `DB_HOST=db` and `DB_PORT=3306` whatever `.env` says, SHALL mount the same folders as `etl` (`output`, `queries`, `src`, `scripts`, `main.py`) and the input folder read-only, and SHALL take the folder to watch from the host variable `INPUT_DIR` (default `./kaggle`).

#### Scenario: Started on purpose
- **WHEN** the user runs `docker compose up -d` without the `tools` profile
- **THEN** the watcher does not start

#### Scenario: Waits for MySQL
- **WHEN** the watcher is started while MySQL is still starting
- **THEN** it starts only after the `db` healthcheck passes

#### Scenario: New data reaches the output files
- **WHEN** the watcher is running on the mock folder and one of the 9 input CSV files is modified
- **THEN** within one minute the `output/*.csv` files are rewritten

#### Scenario: Another input folder
- **WHEN** `INPUT_DIR` (on the host) points to a folder of 9 CSV files (for example the mock of issue #176)
- **THEN** the watcher watches the mock files instead of the Kaggle ones
