## ADDED Requirements

### Requirement: The database settings are read from .env in src/config.py
`src/config.py` SHALL expose `get_db_url()`, which reads `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` (from `.env` through python-dotenv, or from the environment) and returns the SQLAlchemy `mysql+mysqlconnector` connection URL. No credential is written in the code. A password containing special characters SHALL be escaped by `sqlalchemy.engine.URL.create`, not concatenated.

#### Scenario: URL built from the 5 variables
- **WHEN** the 5 variables are set
- **THEN** `get_db_url()` returns a URL with the host, the port (as an integer), the user and the database name, and the driver `mysql+mysqlconnector`

#### Scenario: Password with special characters
- **WHEN** `DB_PASSWORD` is `p@ss/word`
- **THEN** the rendered URL contains `p%40ss%2Fword`

### Requirement: A missing variable gives a clear error
`get_db_url()` SHALL raise a `ValueError` whose message names every missing variable. An empty value counts as missing.

#### Scenario: Several variables missing
- **WHEN** `DB_HOST` and `DB_PASSWORD` are not set
- **THEN** the error reads `Missing environment variables: DB_HOST, DB_PASSWORD`

### Requirement: .env stays git-ignored and .env.example is up to date
`.env` SHALL stay in `.gitignore`. `.env.example` SHALL list the 5 variables `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` with placeholder values only.

#### Scenario: Git status with a local .env
- **WHEN** a `.env` file exists in the project folder
- **THEN** `git status` does not list it, and `git ls-files .env.example` shows the example file
