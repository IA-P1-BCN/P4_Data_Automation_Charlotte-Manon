## ADDED Requirements

### Requirement: Data freshness section in the README
The README SHALL explain how new data reaches the dashboard: the 9 input CSV files, the `watcher` service, the dashboard refresh, how to start the watcher, how to point it to `tests/fixtures/olist_mock`, and a step-by-step check (modify a CSV, see the dashboard change). It SHALL say what happens when the ETL fails (old CSV files stay, the watcher logs the error, `docker compose logs watcher`).

#### Scenario: A new teammate can try it
- **WHEN** a teammate follows the section from a clean clone
- **THEN** they start the watcher, modify an input CSV and see the dashboard figures change without a manual reload
