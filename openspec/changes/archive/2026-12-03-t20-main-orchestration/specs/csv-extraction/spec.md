## ADDED Requirements

### Requirement: python main.py generates the 3 CSV files
`main.py` SHALL read the database settings from the environment, extract and clean the 3 datasets, run the grain validation, then write `pedidos.csv`, `vendedores.csv` and `catalogo_productos.csv` to `output/` (created if missing), without the pandas index column. It prints one line per file with its row count, then `3/3 CSV generated in <folder>`, and exits with code 0.

#### Scenario: Successful run
- **WHEN** MySQL is up with the Olist tables loaded and `python main.py` runs
- **THEN** the 3 CSV files exist in `output/` and the last line printed is `3/3 CSV generated in <folder>`
- **AND** the exit code is 0

### Requirement: No CSV is written when validation fails
The grain validation SHALL run before any file is written, so a failed check leaves `output/` untouched.

#### Scenario: Grain check fails
- **WHEN** `validate_grain` raises a `GrainValidationError`
- **THEN** no CSV is written
- **AND** stderr shows `ERROR: Validation failed, no CSV written.` followed by the message of the failed check, and the exit code is 1

### Requirement: Each failure type has a clear message and a non-zero exit code
`main.py` SHALL catch the expected failures, print one `ERROR: ...` line on stderr (no stack trace) and exit with code 1. A missing or invalid `DB_*` variable gives `Configuration error.` with the variable named. A database error (MySQL unreachable, unknown host, refused login) gives `Cannot reach MySQL.` with the driver message.

#### Scenario: Missing environment variable
- **WHEN** `DB_HOST` is empty or unset
- **THEN** stderr shows `ERROR: Configuration error. Missing environment variables: DB_HOST` and the exit code is 1

#### Scenario: MySQL unreachable
- **WHEN** the host is unknown or the MySQL container is stopped
- **THEN** stderr shows `ERROR: Cannot reach MySQL.` and the exit code is 1, with no stack trace
