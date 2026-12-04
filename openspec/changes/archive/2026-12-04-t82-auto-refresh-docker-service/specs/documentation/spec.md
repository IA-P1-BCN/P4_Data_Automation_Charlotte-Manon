## ADDED Requirements

### Requirement: Data freshness section in the README
The README SHALL explain how new data reaches the dashboard: the 9 input CSV files, the `watcher` service, how the dashboard picks up the new files (manual reload until T83), how to start the watcher, how to point it to another folder of 9 CSV files (the mock is provided by issue #176), and a step-by-step check (modify a CSV, see the watcher rerun and `output/` change). It SHALL say what happens when the ETL fails (old CSV files stay, the watcher logs the error, `docker compose logs watcher`).

#### Scenario: A new teammate can try it
- **WHEN** a teammate follows the section from a clean clone
- **THEN** they start the watcher, modify an input CSV and see the watcher rerun in its logs and the output files change
