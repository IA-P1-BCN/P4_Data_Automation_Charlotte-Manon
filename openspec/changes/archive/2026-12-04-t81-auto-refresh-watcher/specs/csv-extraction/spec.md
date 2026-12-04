## ADDED Requirements

### Requirement: Pipeline reruns when the input CSV files change
`scripts/watch_inputs.py` SHALL poll the 9 input CSV files (the names of `TABLES` in `scripts/load_olist.py`) in the folder given by the `INPUT_DIR` environment variable (default `kaggle`). When their modification times and sizes have been unchanged for 3 seconds and differ from the last handled ones, it SHALL load them into MySQL by calling `load_olist.main(INPUT_DIR)` and, only if the load succeeds (exit code 0), run `python main.py`.

#### Scenario: Files change
- **WHEN** one of the 9 files is modified and then stays unchanged for 3 seconds
- **THEN** the load runs once, then the ETL runs once

#### Scenario: Same files, no rerun
- **WHEN** the watcher polls again and the modification times and sizes are the same as the last handled ones
- **THEN** neither the load nor the ETL runs again

#### Scenario: File missing or still being copied
- **WHEN** one of the 9 files is missing, or its modification time or size changes between two reads
- **THEN** nothing runs until all 9 files exist and are stable

#### Scenario: Load fails
- **WHEN** the load returns a non-zero exit code
- **THEN** the ETL does not run, the watcher keeps polling, and it does not retry until the files change again

#### Scenario: ETL fails
- **WHEN** `main.py` fails (for example a grain check)
- **THEN** the previous `output/*.csv` files are left as they were (the ETL rule) and the watcher keeps polling without retrying until the files change again
