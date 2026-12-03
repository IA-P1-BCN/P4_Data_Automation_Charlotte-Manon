## ADDED Requirements

### Requirement: README lets a reader run the ETL alone
The root `README.md` SHALL give, in order, the prerequisites, the `.env` setup, the Docker commands to start MySQL, load Olist and generate the 3 CSV files, the expected output and exit codes, and a troubleshooting entry for each `ERROR:` message of `main.py`.

#### Scenario: Run the ETL from the README alone
- **WHEN** a reader follows section 9 of the README from a fresh clone
- **THEN** `docker compose run --rm etl` ends with `3/3 CSV generated` and exit code 0

### Requirement: README explains the automation process and grain validation
The root `README.md` SHALL describe the pipeline steps (extract from `queries/`, transform, validate, load through a temporary folder, report), say that the 4 grain checks run before any CSV is written and why they protect the KPIs, say what happens when a check fails, and say how the dashboard picks up new CSV files.

#### Scenario: A grain check fails
- **WHEN** a reader looks up what happens when a grain check fails
- **THEN** the README says no CSV is written, the previous files are kept, and points to the Troubleshooting message

#### Scenario: New data reaches the dashboard
- **WHEN** a reader wants the dashboard to show new data
- **THEN** the README says to run the ETL and reload the page, with no container restart
