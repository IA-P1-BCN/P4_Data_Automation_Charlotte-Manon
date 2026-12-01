## ADDED Requirements

### Requirement: T13 src/config.py: read configuration from .env
The project SHALL deliver T13 (issue #13): src/config.py: read configuration from .env.

#### Scenario: T13 acceptance criteria are met
- WHEN T13 is reviewed against its acceptance criteria
- THEN Reads `DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME`
- AND Clear error if a variable is missing
- AND `.env` stays git-ignored; `.env.example` is up to date
