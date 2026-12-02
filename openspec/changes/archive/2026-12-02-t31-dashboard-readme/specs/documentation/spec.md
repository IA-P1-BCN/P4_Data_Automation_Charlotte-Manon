## ADDED Requirements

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
