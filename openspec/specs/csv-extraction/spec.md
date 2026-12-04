# csv-extraction Specification

## Purpose
Extract the Olist data from MySQL and produce the three CSV files (pedidos, vendedores, catalogo_productos) following the contract.

## Requirements

### Requirement: T09 Agree on grain, KPIs and CSV contract (README)
The project SHALL deliver T09 (issue #9): Agree on grain, KPIs and CSV contract (README).

#### Scenario: T09 acceptance criteria are met
- WHEN T09 is reviewed against its acceptance criteria
- THEN Grain sentence written for each of the 3 CSVs
- AND KPI definitions written
- AND Column list and types written for each CSV
- AND Validation checks listed
- AND Both agree

### Requirement: The 9 Olist CSV files are loaded into MySQL
`scripts/load_olist.py` SHALL read the 9 Kaggle CSV files from the git-ignored `kaggle/` folder and load each one into the MySQL table named in the README (section 3): `customers`, `orders`, `order_items`, `order_payments`, `order_reviews`, `products`, `sellers`, `geolocation` and `categoria_traduccion`. It prints each table name with its number of rows.

#### Scenario: Tables and row counts
- **WHEN** the script has run on the Kaggle files
- **THEN** the 9 tables exist with the exact names above, and `SELECT COUNT(*) FROM orders;` returns 99441
- **AND** the other tables hold the row counts of the README table (112,650 items, 103,886 payments, 99,224 reviews, 32,951 products, 3,095 sellers, 1,000,163 geolocation points, 71 categories, 99,441 customers)

#### Scenario: Missing CSV file
- **WHEN** one of the 9 files is not in `kaggle/`
- **THEN** the script stops with a file-not-found error that names the path

### Requirement: Date columns are converted to dates
The script SHALL convert every column whose name ends with `_date`, `_timestamp` or `_at` from text to a date-time before writing it, so MySQL stores a date type and not text. Other columns are left unchanged.

#### Scenario: Date and non-date columns
- **WHEN** a table contains `order_purchase_timestamp` and `order_id`
- **THEN** `order_purchase_timestamp` is a date-time column and `order_id` stays text

### Requirement: The connection is read from the environment
The script SHALL build the MySQL connection from `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` (read from `.env` or from the container environment), with no credential written in the code. A password containing special characters SHALL work.

#### Scenario: Password with special characters
- **WHEN** `DB_PASSWORD` is `p@ss/word`
- **THEN** the connection URL keeps that exact password

#### Scenario: Missing variable
- **WHEN** one of the `DB_*` variables is not set
- **THEN** the script stops with an error that names the missing variable

### Requirement: The script can be re-run
Each run SHALL replace the 9 tables (drop and recreate), so a second run gives the same data and no duplicate rows. Any index or key added by hand to these tables is lost by a re-run, and the README says so.

#### Scenario: Second run
- **WHEN** the script is run twice
- **THEN** `SELECT COUNT(*) FROM orders;` still returns 99441

### Requirement: The script runs inside Docker
The `etl` service SHALL mount `scripts/` and `kaggle/` (read-only) so that `docker compose run --rm etl python -m scripts.load_olist` loads the data with `DB_HOST=db`. The README documents this command.

#### Scenario: Load from the etl container
- **WHEN** `db` is healthy and the Kaggle files are in `kaggle/`
- **THEN** the command above loads the 9 tables into the Docker MySQL

### Requirement: Kaggle files are never committed
The `kaggle/` folder SHALL stay in `.gitignore`: the raw Olist files are neither committed nor part of a pull request (CC BY-NC-SA 4.0 dataset).

#### Scenario: Git status after loading
- **WHEN** the Kaggle files are in `kaggle/`
- **THEN** `git status` does not list them

### Requirement: pedidos.sql returns one row per order
`queries/pedidos.sql` SHALL return exactly one row per order (grain: `order_id`), with no filter on `order_status`, so that all 99,441 orders are kept and revenue can be checked against `order_payments`. Payments and reviews SHALL be aggregated per order in subqueries BEFORE they are joined, so an order is never repeated.

#### Scenario: One row per order
- **WHEN** `pedidos.sql` runs on the loaded Olist tables
- **THEN** it returns 99441 rows and `order_id` is unique

### Requirement: pedidos.sql columns follow the CSV contract
The result SHALL have, in this order, the columns of README section 5.1: `order_id`, `customer_unique_id`, `customer_state`, `purchase_date`, `purchase_year`, `purchase_month`, `order_status`, `payment_total`, `delivery_days`, `is_late`, `review_score`. `customer_unique_id` SHALL come from `customers` (not `customer_id`).

#### Scenario: Column names and order
- **WHEN** `pedidos.sql` runs
- **THEN** the columns are exactly the 11 above, in that order

### Requirement: payment_total is the sum of payments, NULL without payment
`payment_total` SHALL be the sum of `payment_value` of the order, and NULL when the order has no payment row. An order whose payments sum to 0 (vouchers) keeps 0.

#### Scenario: Revenue check
- **WHEN** `payment_total` is summed over all rows
- **THEN** the result equals `SUM(payment_value)` of `order_payments`

#### Scenario: Order without payment
- **WHEN** an order has no row in `order_payments`
- **THEN** its `payment_total` is NULL, not 0

### Requirement: review_score is NULL without review
`review_score` SHALL be the average score of the order's reviews, and NULL when the order has no review (no score is invented).

#### Scenario: Order without review
- **WHEN** an order has no row in `order_reviews`
- **THEN** its `review_score` is NULL

### Requirement: delivery fields are NULL when not delivered
`delivery_days` SHALL be the number of days from purchase to customer delivery, and `is_late` SHALL be 1 if the delivery date is after the estimated date (compared as dates, not timestamps, so a delivery on the estimated day is on time) and 0 otherwise. Both SHALL be NULL unless the order status is `delivered` and it has a delivery date.

#### Scenario: Order not delivered
- **WHEN** an order has no `order_delivered_customer_date`
- **THEN** its `delivery_days` and `is_late` are NULL

#### Scenario: Canceled order with a delivery date
- **WHEN** an order is `canceled` but has an `order_delivered_customer_date`
- **THEN** its `delivery_days` and `is_late` are NULL

### Requirement: catalogo_productos.sql returns one row per sold item
`queries/catalogo_productos.sql` SHALL return exactly one row per sold item (grain: `order_id` + `order_item_id`), starting from `order_items`, with no filter on `order_status` and no aggregation. Orders and customers SHALL be reached through inner joins (every item has an order and every order has a customer), so no item is lost or repeated. Products and the category translation SHALL be left joins, so an item whose product has no category or no translation is kept.

#### Scenario: One row per item
- **WHEN** `catalogo_productos.sql` runs on the loaded Olist tables
- **THEN** it returns 112650 rows and (`order_id`, `order_item_id`) is unique

### Requirement: catalogo_productos.sql columns follow the CSV contract
The result SHALL have, in this order, the columns of README section 5.3: `order_id`, `order_item_id`, `category_en`, `seller_id`, `price`, `freight_value`, `purchase_year`, `customer_state`. `purchase_year` SHALL be the year of `order_purchase_timestamp` and `customer_state` SHALL come from `customers`.

#### Scenario: Column names and order
- **WHEN** `catalogo_productos.sql` runs
- **THEN** the columns are exactly the 8 above, in that order

### Requirement: category_en is never NULL
`category_en` SHALL be the English name from `categoria_traduccion`, else the Portuguese `product_category_name`, else `'unknown'` (products with no category, categories with no translation).

#### Scenario: Item without English category
- **WHEN** an item's product has no category, or its category has no translation
- **THEN** its `category_en` is the Portuguese name, or `'unknown'` if the product has no category, and never NULL

### Requirement: The database settings are read from .env in src/config.py
`src/config.py` SHALL expose `get_db_url()`, which reads `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` from the environment and returns the SQLAlchemy `mysql+mysqlconnector` connection URL. Importing `src.config` SHALL NOT read `.env`: the entry points (`main.py`, `scripts/load_olist.py`) call `load_dotenv()` when they start. No credential is written in the code. A password containing special characters SHALL be escaped by `sqlalchemy.engine.URL.create`, not concatenated.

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

### Requirement: Sellers query returns one row per seller
`queries/vendedores.sql` SHALL return exactly one row per `seller_id`, with the
columns `seller_id`, `seller_state`, `n_orders`, `n_items`, `revenue` and
`avg_review_score`, in this order (README section 5.2).

#### Scenario: One row per seller
- **WHEN** the query runs on the loaded Olist data
- **THEN** `seller_id` is unique
- **AND** there are at most 3095 rows
- **AND** the columns match the contract

### Requirement: Seller revenue is the sum of item prices
`revenue` SHALL be the sum of `order_items.price` per seller, with no freight and
no vouchers, and this definition SHALL be documented in the SQL file.

#### Scenario: Revenue matches the items
- **WHEN** `revenue` is summed over all sellers
- **THEN** it equals `SUM(price)` of `order_items`
- **AND** `n_items` summed over all sellers equals the number of rows of `order_items`

### Requirement: Seller review score counts each order once
`avg_review_score` SHALL be the mean, over the distinct (seller, order) pairs of
a seller, of one score per order. It SHALL be NULL when the seller has no review.
Items and reviews SHALL be aggregated before joining so no order is counted twice.

#### Scenario: Several items from one seller in one order
- **GIVEN** an order with several items from the same seller
- **WHEN** `avg_review_score` is computed
- **THEN** that order's score counts once for that seller

### Requirement: Sellers CSV ignores the dashboard filters
`vendedores` has no year or customer state column, so the dashboard filters
SHALL NOT apply to it (README section 5.4).

#### Scenario: Filter note
- **WHEN** the contract is read
- **THEN** it states that `vendedores` only feeds the seller KPIs, which ignore the filters

### Requirement: extract runs a query file and returns a DataFrame
`src/olist_ETL.py` SHALL expose `extract(name, engine, queries_dir=QUERIES_DIR)`, which reads `<queries_dir>/<name>.sql` and returns the result of that query as a pandas DataFrame. `queries_dir` is optional and defaults to the project `queries/` folder; tests pass another folder. The SQLAlchemy `engine` is a parameter, so the module holds no credential.

#### Scenario: Query file to DataFrame
- **WHEN** `extract("pedidos", engine)` is called on the loaded Olist database
- **THEN** it returns a DataFrame with the columns of `queries/pedidos.sql`

#### Scenario: Unknown query name
- **WHEN** `queries/<name>.sql` does not exist
- **THEN** a file-not-found error naming the path is raised

### Requirement: transform applies the light cleaning of the pedidos dataset
`transform(name, df)` SHALL return a new DataFrame and leave its input unchanged. For `pedidos`, it SHALL convert `purchase_date` to a date-time and `delivery_days` and `is_late` to the nullable integer type `Int64`, so NULL stays NULL and integers are not shown as floats. The `vendedores` and `catalogo_productos` DataFrames are returned unchanged.

#### Scenario: pedidos types
- **WHEN** `transform("pedidos", df)` receives `delivery_days = [8.0, NULL]`
- **THEN** `delivery_days` and `is_late` have the `Int64` type and the NULL is kept

#### Scenario: Input is not modified
- **WHEN** `transform("pedidos", df)` has run
- **THEN** `purchase_date` in the original `df` is still text

### Requirement: build_datasets returns one clean DataFrame per dataset
`build_datasets(engine)` SHALL run `extract` then `transform` for `pedidos`, `vendedores` and `catalogo_productos`, and return them in a dict keyed by those names.

#### Scenario: The 3 queries
- **WHEN** `build_datasets(engine)` is called on the loaded Olist database
- **THEN** the dict has exactly the 3 keys above and each DataFrame has rows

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

### Requirement: The 3 CSV files are replaced all together
`main.py` SHALL write the 3 files to a temporary folder inside `output/`, check that each existing target can be opened for writing, and only then move them into place. If any step fails (disk error, file locked by another program, unwritable folder), the CSV files already in `output/` SHALL be left as they were, the temporary folder SHALL be removed, and `main.py` prints one `ERROR: Cannot write the CSV files ...` line and exits with code 1.

#### Scenario: A target file is locked
- **WHEN** `vendedores.csv` cannot be opened for writing (for example open in Excel on Windows)
- **THEN** `pedidos.csv` and `catalogo_productos.csv` are not replaced either, and the exit code is 1

### Requirement: The loading script checks every table
`scripts/load_olist.py` SHALL compare, after loading each table, the number of rows in MySQL with the number of rows of the CSV, and SHALL report a missing CSV file or a failed load as one `ERROR:` line with exit code 1, never a traceback.

#### Scenario: Table shorter than the CSV
- **WHEN** MySQL holds fewer rows than the CSV after loading a table
- **THEN** the script stops with an error naming the table and both counts

#### Scenario: Kaggle file missing
- **WHEN** a CSV file is not in `kaggle/`
- **THEN** the script prints one `ERROR:` line naming the file and exits with code 1

### Requirement: Pipeline reruns when the input CSV files change
`scripts/watch_inputs.py` SHALL poll the 9 input CSV files (the names of `TABLES` in `scripts/load_olist.py`) in the folder given by the `INPUT_DIR` environment variable (default `kaggle`). When their modification times and sizes have been unchanged for 3 seconds and differ from the last handled ones, it SHALL load them into MySQL by calling `load_olist.main(INPUT_DIR)` and, only if the load succeeds (exit code 0), run `python main.py`. The first poll after startup counts as a change (nothing was handled yet), so every start runs one full load and ETL. An unexpected error during a run (for example a locked file) SHALL be printed as one `ERROR:` line and SHALL NOT stop the watcher.

#### Scenario: Files change
- **WHEN** one of the 9 files is modified and then stays unchanged for 3 seconds
- **THEN** the load runs once, then the ETL runs once

#### Scenario: Same files, no rerun
- **WHEN** the watcher polls again and the modification times and sizes are the same as the last handled ones
- **THEN** neither the load nor the ETL runs again

#### Scenario: File missing or still being copied
- **WHEN** one of the 9 files is missing, or its modification time or size changes between two reads
- **THEN** nothing runs until all 9 files exist and are stable

#### Scenario: Load fails
- **WHEN** the load returns a non-zero exit code
- **THEN** the ETL does not run, the watcher keeps polling, and it does not retry until the files change again

#### Scenario: ETL fails
- **WHEN** `main.py` fails (for example a grain check)
- **THEN** the previous `output/*.csv` files are left as they were (the ETL rule) and the watcher keeps polling without retrying until the files change again

### Requirement: T21 Deliver first real CSVs to the dashboard (milestone)
The project SHALL deliver T21 (issue #21): Deliver first real CSVs to the dashboard (milestone).

#### Scenario: T21 acceptance criteria are met
- WHEN T21 is reviewed against its acceptance criteria
- THEN At least `pedidos.csv` generated from real data
- AND Manon notified in the issue
