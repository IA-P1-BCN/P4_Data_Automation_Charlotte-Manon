## ADDED Requirements

### Requirement: T12 Script to load the Olist CSVs into MySQL
The project SHALL deliver T12 (issue #12): Script to load the Olist CSVs into MySQL.

#### Scenario: T12 acceptance criteria are met
- WHEN T12 is reviewed against its acceptance criteria
- THEN `SELECT COUNT(*) FROM orders;` returns 99441
- AND All 9 tables exist with the expected names
- AND Works inside Docker (`DB_HOST=db`)
- AND Kaggle files are never committed
