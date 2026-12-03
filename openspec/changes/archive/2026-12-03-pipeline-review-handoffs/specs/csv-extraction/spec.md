## MODIFIED Requirements

### Requirement: delivery fields are NULL when not delivered
`delivery_days` SHALL be the number of days from purchase to customer delivery, and `is_late` SHALL be 1 if the delivery date is after the estimated date (compared as dates, not timestamps, so a delivery on the estimated day is on time) and 0 otherwise. Both SHALL be NULL unless the order status is `delivered` and it has a delivery date.

#### Scenario: Order not delivered
- **WHEN** an order has no `order_delivered_customer_date`
- **THEN** its `delivery_days` and `is_late` are NULL

#### Scenario: Canceled order with a delivery date
- **WHEN** an order is `canceled` but has an `order_delivered_customer_date`
- **THEN** its `delivery_days` and `is_late` are NULL

### Requirement: The database settings are read from .env in src/config.py
`src/config.py` SHALL expose `get_db_url()`, which reads `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` from the environment and returns the SQLAlchemy `mysql+mysqlconnector` connection URL. Importing `src.config` SHALL NOT read `.env`: the entry points (`main.py`, `scripts/load_olist.py`) call `load_dotenv()` when they start. No credential is written in the code. A password containing special characters SHALL be escaped by `sqlalchemy.engine.URL.create`, not concatenated.

#### Scenario: URL built from the 5 variables
- **WHEN** the 5 variables are set
- **THEN** `get_db_url()` returns a URL with the host, the port (as an integer), the user and the database name, and the driver `mysql+mysqlconnector`

#### Scenario: Password with special characters
- **WHEN** `DB_PASSWORD` is `p@ss/word`
- **THEN** the rendered URL contains `p%40ss%2Fword`

## ADDED Requirements

### Requirement: The loading script checks every table
`scripts/load_olist.py` SHALL compare, after loading each table, the number of rows in MySQL with the number of rows of the CSV, and SHALL report a missing CSV file or a failed load as one `ERROR:` line with exit code 1, never a traceback.

#### Scenario: Table shorter than the CSV
- **WHEN** MySQL holds fewer rows than the CSV after loading a table
- **THEN** the script stops with an error naming the table and both counts

#### Scenario: Kaggle file missing
- **WHEN** a CSV file is not in `kaggle/`
- **THEN** the script prints one `ERROR:` line naming the file and exits with code 1
