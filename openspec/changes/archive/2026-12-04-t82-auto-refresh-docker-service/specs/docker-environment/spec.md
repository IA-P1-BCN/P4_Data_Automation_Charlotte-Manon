## ADDED Requirements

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
