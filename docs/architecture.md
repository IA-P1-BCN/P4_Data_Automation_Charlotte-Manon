# How the project works

Read this page next to the diagram. Goal: understand the whole project in under 10 minutes.

![Architecture: from the raw data to the dashboard](architecture-full.png)

Source: [`architecture-full.mmd`](architecture-full.mmd) (Mermaid; paste it in https://mermaid.live to zoom or edit).

## The idea in one paragraph

We take the 9 raw Olist CSV files, load them into MySQL, run 3 SQL queries that each produce one clean table, **check that those tables are correct**, save them as 3 CSV files, and a Streamlit dashboard reads those 3 files. The 3 CSV files are the **only contract** between the two halves: the pipeline writes them, the dashboard reads them, and neither knows about the other.

```
Kaggle CSV -> MySQL -> 3 SQL queries -> Python (clean + check) -> 3 CSV -> dashboard
```

## Step by step

### Step 1. Put the raw data in a database (done)

| File | What it does |
|---|---|
| `scripts/load_olist.py` | Reads the 9 files of `kaggle/` and copies each one into a MySQL table (`orders`, `order_items`, `order_payments`, `customers`, ...). |
| `src/config.py` | `get_db_url()` reads `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` from `.env` and builds the database address. Everything that talks to MySQL uses it. |
| `docker-compose.yml` | Starts the `db` service (MySQL 8.4). On your machine it is reachable on port **3307** (bound to `127.0.0.1`, not the network). |

### Step 2. Ask the database 3 questions (done)

Each SQL file answers one question. The sentence "one line = one ___" is the **grain**.

| File | One line is... | Main columns |
|---|---|---|
| `queries/pedidos.sql` | one **order** | `order_id`, `customer_unique_id`, `customer_state`, `purchase_date`, `payment_total`, `delivery_days`, `is_late`, `review_score` |
| `queries/vendedores.sql` | one **seller** | `seller_id`, `seller_state`, `n_orders`, `n_items`, `revenue`, `avg_review_score` |
| `queries/catalogo_productos.sql` | one **sold item** | `order_id`, `order_item_id`, `category_en`, `seller_id`, `price`, `freight_value`, `purchase_year`, `customer_state` |

**Why the grain matters (the "grain trap").** An order can have several items, several payments and several reviews. If you join those tables without summing them first, each order is repeated and the revenue is about 26 % too high. So the queries **sum payments and average reviews before joining**. Step 3 then checks that this was really done.

### Step 3. Python cleans and checks (`src/olist_ETL.py`)

| Function | Gets | Gives back |
|---|---|---|
| `extract(name, engine)` | a query name, e.g. `"pedidos"` | the result of `queries/pedidos.sql` as a table (DataFrame) |
| `transform(name, df)` | a raw table | a copy with the right types: `purchase_date` as a date, `delivery_days` and `is_late` as whole numbers that can be empty (`Int64`) |
| `build_datasets(engine)` | the database | a dictionary `{"pedidos": ..., "vendedores": ..., "catalogo_productos": ...}` (extract + transform for each query) |
| `validate_grain(datasets, engine)` | that dictionary and the database | nothing if all is well, otherwise raises `GrainValidationError` |

`validate_grain` is the safety net (ticket T19). It runs these checks on every run (same list as README section 7):

1. No dataset is empty.
2. Each dataset has exactly the columns of the CSV contract, in order (`CONTRACT_COLUMNS` in `src/olist_ETL.py`).
3. `order_id` is unique in `pedidos`, `seller_id` in `vendedores`, (`order_id`, `order_item_id`) in `catalogo_productos`.
4. Fewer than 1% of orders have an empty `payment_total` (`MAX_UNPAID_SHARE`).
5. `SUM(payment_total)` in `pedidos` equals `SUM(payment_value)` in `order_payments`; `SUM(price)` in `catalogo_productos` and `SUM(revenue)` in `vendedores` equal `SUM(price)` in `order_items`. Sums are compared in whole cents (no tolerance). If a source table is empty it raises an error.

When a check fails the message says **which** check and **by how much**, for example:
`revenue: SUM(payment_total) in pedidos is 35.00, SUM(payment_value) in order_payments is 30.00 (difference +5.00)`.
The caller must then stop **before** writing any CSV, so a wrong file never reaches the dashboard.

### Step 4. Write the 3 CSV files (`main.py`, T20, done)

`main.py` is the **single command** of the project (`python main.py`, or `docker compose run --rm etl`). Its function `run()` does, in order:

1. build the database address with `get_db_url()` (`src/config.py`) and connect to MySQL;
2. `build_datasets` (steps 2 and 3);
3. `validate_grain`, **before** writing anything;
4. write `output/pedidos.csv`, `output/vendedores.csv` and `output/catalogo_productos.csv` (`output/` is created if missing, no index column), one line per file with its row count;
5. print `3/3 CSV generated in <folder>` and return `0`.

`run()` **returns** the exit code instead of calling `sys.exit` itself; only the last lines of the file do `sys.exit(run())`. That makes it easy to test without MySQL (`tests/test_main.py`).

When something goes wrong, `run()` prints **one** `ERROR: ...` line on stderr (no stack trace) and returns `1`:

| What fails | Exception caught | Message starts with |
|---|---|---|
| A `DB_*` variable is missing or `DB_PORT` is not a number | `ValueError` (from `get_db_url`) | `ERROR: Configuration error.` + the variable name |
| `DB_*` values cannot become a connection URL, or the MySQL driver is missing | `ArgumentError`, `ImportError` (from `create_engine`) | `ERROR: Invalid database settings.` |
| MySQL is stopped, the host is unknown, the login is refused | `OperationalError`, or a `DatabaseError` whose MySQL error number is a connection one (2002, 2003, 2005, 2006, 2013, 1045, 1049) | `ERROR: Cannot reach MySQL.` + the driver message |
| MySQL answers but a query fails (e.g. table missing because Olist is not loaded) | any other `DatabaseError` | `ERROR: The database query failed. Is Olist loaded?` |
| A grain check fails (step 3) | `GrainValidationError` | `ERROR: Validation failed, no CSV written.` + which check and by how much |
| A file cannot be written (open in Excel, read-only folder) | `OSError` | `ERROR: Cannot write the CSV files ...` |
| Anything else | `Exception` (last net) | `ERROR: Unexpected error (<type>): ...` |

`ValueError` is caught only around `get_db_url()`, so an error raised later (e.g. by pandas) is never mislabelled as a configuration problem. The engine created by `run()` is closed (`dispose`) in a `finally`.

**The files are replaced all together.** The 3 CSV files are first written into a temporary folder inside `output/`; before moving them in, `run()` checks that each existing target can be opened for writing (a file open in Excel on Windows cannot). Only then are they renamed into place. So a failure never leaves a new `pedidos.csv` next to an old `vendedores.csv`, which the dashboard would read as consistent data.

Until the dashboard reads the real files (T21, T34), `dashboard/mock_data.py` writes **fake** CSV files with the same columns (rows start with `mock-`). The dashboard shows a banner when it detects mock data.

> The safety net is now real: `validate_grain` runs on every `python main.py`, and a failed check leaves `output/` untouched.

### Optional: rerun steps 1 to 4 by itself (`scripts/watch_inputs.py`, T81)

A small loop watches the 9 input files (`INPUT_DIR`, default `kaggle/`). Every 5 seconds it reads the last-modified time and the size of each file. When all 9 exist and have not changed for 3 seconds (so a copy in progress is never loaded), it runs `load_olist.main(INPUT_DIR)` and, only if that succeeds, `python main.py`. If either one fails, it does not retry until the files change again. Same safety net as a manual run: a failed grain check leaves `output/` untouched.

Start it with `docker compose --profile tools up -d watcher` (T82: same `p4-olist` image as `etl`, waits for a healthy `db`, mounts `INPUT_DIR` read-only at `/app/input`, logs with `docker compose logs watcher`), or without Docker with `uv run python -m scripts.watch_inputs` (`DB_HOST=localhost`, `DB_PORT=3307`). Planned next: a dashboard that reloads when the 3 CSV change (T83).

### Step 5. The dashboard (`dashboard/`, Streamlit, http://localhost:8501)

| File | What it does |
|---|---|
| `app.py` | The page. Reads the 3 CSV files (`load_csv`, cached), draws the sidebar filters, calls the files below, shows a message if a CSV is missing. |
| `kpis.py` | Computes the numbers: total revenue, order count, average ticket, late-delivery share, average delivery days, review score, unique and repeat customers, change against the previous year. |
| `charts.py` | Builds the Plotly graphs: customers, revenue by state, clickable map of Brazil, monthly trend, top sellers and categories. |
| `delivery.py` | Data and graphs of the **Delivery and satisfaction** tab (T39): review score on time vs late, late-delivery rate by state. |
| `tables.py` | The state summary table and its CSV download. |
| `assets/brazil_states.geojson` | The shapes of the Brazilian states, used by the map. |

The dashboard only gets `output/` in read-only mode (`docker-compose.yml`): it can never modify the data.

## What guards the quality

| What | Where |
|---|---|
| Tests (pytest) | `tests/`: one file per module, e.g. `tests/test_olist_etl.py` for the ETL and the grain checks. Tests that need MySQL are skipped when it is not reachable. |
| Lint (ruff) and Docker build | `.github/workflows/ci.yml`, on every pull request to `dev` or `main`. |
| Specs | `openspec/`: one change per ticket, archived when the ticket is done. |

## Status

| Part | Ticket | State |
|---|---|---|
| Load Kaggle files into MySQL, config | T12, T13 | done |
| The 3 SQL queries | T14, T16, T17 | done |
| `extract`, `transform`, `build_datasets` | T18 | done |
| `validate_grain` | T19 | done (PR #115 merged) |
| `main.py`, error handling, CSV writing | T20 | done (3 CSV written on the real database, 111 tests pass) |
| Watcher: rerun the pipeline when the 9 input CSV change | T81 | done (`scripts/watch_inputs.py`) |
| Docker `watcher` service | T82 | done (`docker-compose.yml`, profile `tools`) |
| Dashboard auto-reload | T83 | planned (OpenSpec written), no code yet |
| First real CSV files into the dashboard | T21, T34 | planned (OpenSpec written), no code yet |
| README: ETL and automation explanation | T22 | planned (OpenSpec written), no code yet |
| Dashboard | T23 to T33, T37 to T39 | done, on the mock data until T21 and T34 bring the real CSV files |

## Run it

- Dashboard: `docker compose up dashboard`, then open http://localhost:8501.
- Tests: `uv run pytest`. Lint: `uv run ruff check src tests dashboard scripts main.py`.
- Real ETL: `docker compose run --rm etl`, or from your machine `uv run python main.py` with `DB_HOST=localhost` and `DB_PORT=3307` in `.env` (the `etl` service always uses `DB_HOST=db` and `DB_PORT=3306` inside Docker; one-run forms for macOS and PowerShell are in the README, step 6). Exit code `0` = success, `1` = failure.
