# documentation Specification

## Purpose
Keep the documentation and team conventions complete so anyone can understand and run the project.

## Requirements

### Requirement: T10 Set Git conventions and PR template
The project SHALL deliver T10 (issue #10): Set Git conventions and PR template.

#### Scenario: T10 acceptance criteria are met
- WHEN T10 is reviewed against its acceptance criteria
- THEN `.github/pull_request_template.md` added
- AND Branch/commit rules written in README or CONTRIBUTING
- AND `main` protected or rule agreed

### Requirement: Dashboard README explains how to run it
`dashboard/README.md` SHALL give the commands to start the dashboard with Docker, with mock data when MySQL is not available, and locally with `uv`, and say how to refresh it after the ETL writes new CSVs and what the page shows when a CSV is missing.

#### Scenario: Run commands work
- **WHEN** a reader follows the Docker and mock-data commands from the project root
- **THEN** the dashboard answers on http://localhost:8501

### Requirement: Dashboard README explains KPIs, charts and filters
`dashboard/README.md` SHALL list the 8 KPIs, explain each chart in one line with its source CSV, and say which filters apply to which CSV, stating that seller KPIs are never filtered.

#### Scenario: Every chart is explained
- **WHEN** a reader looks for a chart shown on the page
- **THEN** the README has one line for it, naming the CSV it is built from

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

### Requirement: Data freshness section in the README
The README SHALL explain how new data reaches the dashboard: the 9 input CSV files, the `watcher` service, how the dashboard picks up the new files (manual reload until T83), how to start the watcher, how to point it to another folder of 9 CSV files (the mock is provided by issue #176), and a step-by-step check (modify a CSV, see the watcher rerun and `output/` change). It SHALL say what happens when the ETL fails (old CSV files stay, the watcher logs the error, `docker compose logs watcher`).

#### Scenario: A new teammate can try it
- **WHEN** a teammate follows the section from a clean clone
- **THEN** they start the watcher, modify an input CSV and see the watcher rerun in its logs and the output files change

### Requirement: T34 Integrate real CSVs with the dashboard and cross-check totals
The project SHALL deliver T34 (issue #34): Integrate real CSVs with the dashboard and cross-check totals.

#### Scenario: T34 acceptance criteria are met
- WHEN T34 is reviewed against its acceptance criteria
- THEN Dashboard shows real data without errors
- AND Revenue KPI matches MySQL payments
- AND All 4 charts and 2 filters work

### Requirement: T35 Clean-clone test: run everything from the README only
The project SHALL deliver T35 (issue #35): Clean-clone test: run everything from the README only.

#### Scenario: T35 acceptance criteria are met
- WHEN T35 is reviewed against its acceptance criteria
- THEN Works on a fresh clone
- AND README fixed where it was unclear

### Requirement: T36 Final README review
The project SHALL deliver T36 (issue #36): Final README review.

#### Scenario: T36 acceptance criteria are met
- WHEN T36 is reviewed against its acceptance criteria
- THEN README complete and in English
- AND No outdated instructions
