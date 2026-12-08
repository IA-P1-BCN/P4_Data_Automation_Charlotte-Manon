# How the project works

Read this page next to the diagram. Goal: understand the whole project in under 10 minutes.

**The diagram:** [`architecture-full.mmd`](architecture-full.mmd) (Mermaid). GitHub draws it when you open the file; to zoom or edit, paste it in https://mermaid.live. Every box has a **title in capitals** (INPUT, AUTOMATION, THE PIPELINE, THE CONTRACT, THE DASHBOARD, SUPPORT) and an "In plain words" line. Read it left to right.

## The idea in one paragraph

We take the 9 raw Olist CSV files, load them into MySQL, run 3 SQL queries that each produce one clean table, **check that those tables are correct**, save them as 3 CSV files, and a Streamlit dashboard reads those 3 files. The 3 CSV files are the **only contract** between the two halves: the pipeline writes them, the dashboard reads them, and neither knows about the other. An optional **watcher** reruns the whole pipeline by itself when the 9 input files change, and the dashboard notices the new files and offers to refresh.

```
Kaggle CSV -> MySQL -> 3 SQL queries -> Python (clean + check) -> 3 CSV -> dashboard
     ^                                                                        |
     └── watcher: reruns everything when the 9 files change      "New data" banner
```

## The 5 blocks of the diagram

| Block | What it is | Docker service |
|---|---|---|
| INPUT | The 9 Kaggle CSV files in `kaggle/` (git-ignored) | none (a folder) |
| AUTOMATION (watcher) | Optional guard that reruns the pipeline when the 9 files change | `watcher` (profile `tools`) |
| THE PIPELINE (ETL) | Steps 1 to 4 below: load, ask, clean and check, write | `db` (MySQL) and `etl` (profile `tools`, on demand) |
| THE CONTRACT | The 3 files of `output/` | none (a folder) |
| THE DASHBOARD | Streamlit page that reads the contract | `dashboard` (port 8501) |

A sixth block, SUPPORT, groups the tools around the flow: config, mock data, cross-check script, CI.

## Step by step

### Step 1. Put the raw data in a database (`scripts/load_olist.py`)

| File | What it does |
|---|---|
| `scripts/load_olist.py` | Reads the 9 files of `kaggle/` and replaces each MySQL table (`orders`, `order_items`, `order_payments`, `customers`, ...), then checks that MySQL holds as many rows as the CSV. Safe to re-run. Returns `0` or `1`. |
| `src/config.py` | `get_db_url()` reads `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` from `.env` and builds the database address. Everything that talks to MySQL uses it. |
| `docker-compose.yml` | Starts the `db` service (MySQL 8.4). On your machine it is reachable on port **3307** (bound to `127.0.0.1`, not the network). |

### Step 2. Ask the database 3 questions (`queries/`)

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

`validate_grain` is the safety net. It runs these **8 checks** on every run (same list as README section 7):

1. No dataset is empty.
2. Each dataset has exactly the columns of the CSV contract, in order (`CONTRACT_COLUMNS`).
3. `order_id` is unique in `pedidos`.
4. `seller_id` is unique in `vendedores`.
5. (`order_id`, `order_item_id`) is unique in `catalogo_productos`.
6. Fewer than 1% of orders have an empty `payment_total` (`MAX_UNPAID_SHARE`).
7. `SUM(payment_total)` in `pedidos` equals `SUM(payment_value)` in `order_payments`.
8. `SUM(price)` in `catalogo_productos` and `SUM(revenue)` in `vendedores` equal `SUM(price)` in `order_items`.

Sums are compared in whole cents (no tolerance). When a check fails the message says **which** check and **by how much**, for example:
`revenue: SUM(payment_total) in pedidos is 35.00, SUM(payment_value) in order_payments is 30.00 (difference +5.00)`.
The caller then stops **before** writing any CSV, so a wrong file never reaches the dashboard.

### Step 4. Write the 3 CSV files (`main.py`)

`main.py` is the **single command** of the project (`python main.py`, or `docker compose run --rm etl`). Its function `run()` does, in order:

1. build the database address with `get_db_url()` and connect to MySQL;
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
| MySQL answers but a query fails (e.g. table missing because Olist is not loaded) | any other `DatabaseError` (pandas wraps it, `run()` unwraps it) | `ERROR: The database query failed. Is Olist loaded?` |
| A grain check fails (step 3) | `GrainValidationError` | `ERROR: Validation failed, no CSV written.` + which check and by how much |
| A file cannot be written (open in Excel, read-only folder) | `OSError` | `ERROR: Cannot write the CSV files ...` |
| Anything else | `Exception` (last net) | `ERROR: Unexpected error (<type>): ...` on one line |

`ValueError` is caught only around `get_db_url()`, so an error raised later (e.g. by pandas) is never mislabelled as a configuration problem. The engine created by `run()` is closed (`dispose`) in a `finally`.

**The files are replaced all together.** The 3 CSV files are first written into a temporary folder inside `output/`; before moving them in, `run()` checks that each existing target can be opened for writing (a file open in Excel on Windows cannot). Only then are they renamed into place. So a failure never leaves a new `pedidos.csv` next to an old `vendedores.csv`, which the dashboard would read as consistent data.

### Optional: rerun steps 1 to 4 by itself (the watcher, `scripts/watch_inputs.py`)

A small loop watches the 9 input files (`INPUT_DIR`, default `kaggle/`):

1. Every 5 seconds (`POLL_SECONDS`) it reads the last-modified time **and the size** of each file (`signature()`; the size catches a replacement that keeps the same date).
2. When all 9 files exist and have not changed for 3 seconds (`STABLE_SECONDS`, so a copy in progress is never loaded), it runs `load_olist.main(INPUT_DIR)` and, only if that succeeds, `python main.py` from the repo root.
3. If either one fails, it prints `ERROR: ...` and does **not** retry until the files change again. An unexpected exception never stops the loop.

Same safety net as a manual run: a failed grain check leaves `output/` untouched. If the **load** fails midway, MySQL is left half replaced while `output/` still holds the previous CSV (README, "Data freshness").

Start it with `docker compose --profile tools up -d watcher` (same `p4-olist` image as `etl`, waits for a healthy `db`, mounts `INPUT_DIR` read-only at `/app/input`, logs with `docker compose logs -f watcher`), or without Docker with `uv run python -m scripts.watch_inputs` (`DB_HOST=localhost`, `DB_PORT=3307`).

### Step 5. The dashboard (`dashboard/`, Streamlit, http://localhost:8501)

| File | What it does |
|---|---|
| `app.py` | The page. Reads the 3 CSV files (`load_csv`, cached by file modification time), draws the sidebar filters (year, state), calls the files below, shows a message if a CSV is missing or unreadable. Three tabs: **Overview**, **Delivery and satisfaction** and **Film** (plays the recorded film of the findings). |
| `freshness.py` | Is the data new? `current_versions` reads the modification time of each CSV, `data_as_of` builds the "Data as of ..." line (UTC), `has_new_data` compares two readings. No Streamlit code. |
| `kpis.py` | Computes the numbers: total revenue, order count, average ticket, late-delivery share, average delivery days, review score, unique and repeat customers, seller KPIs, change against the previous year. |
| `charts.py` | Builds the Plotly graphs: customers, revenue by state, clickable map of Brazil, monthly trend, top sellers and categories. |
| `delivery.py` | Data and graphs of the **Delivery and satisfaction** tab: review score on time vs late, late-delivery rate by state. |
| `tables.py` | The state summary table and its CSV download. |
| `mock_data.py` | Writes **fake** CSV files with the same columns (ids start with `mock-`), to build the dashboard without MySQL. The page shows a "Mock data" banner when it detects them. |
| `assets/brazil_states.geojson` | The shapes of the Brazilian states, used by the map. |

The dashboard only gets `output/` in read-only mode (`docker-compose.yml`): it can never modify the data.

**How the page notices new data.** Every run of the page reloads what is on disk: the file's modification time is part of the `load_csv` cache key, so a rewritten file is re-read. In addition, a fragment re-checks the files every 30 seconds without rerunning the page: if they changed, a "New data is available" banner appears with a **Refresh now** button. A **Refresh data** button sits next to the "Data as of" line. With the watcher running, the whole chain is automatic up to that click.

## The support tools

| Tool | Where | What it does |
|---|---|---|
| Config | `src/config.py`, `.env` | `get_db_url()`; `.env` is read only by the entry points (`main.py`, `load_olist.py`, `watch_inputs.py`, `crosscheck_dashboard.py`), not at import. |
| Mock data | `dashboard/mock_data.py` | Fake CSV files with the same columns. |
| Mock orders | `scripts/make_mock_orders.py` | Copies the 9 Kaggle files into `kaggle_update/` and adds about 50 mock orders (ids start with `mock-`) to 5 of them: a demo of new data for the watcher. |
| Cross-check | `scripts/crosscheck_dashboard.py` | Recomputes 6 dashboard KPIs (revenue, orders, late share, delivery time, review score, unique customers) from raw SQL on the Olist tables and compares them with the dashboard's own functions applied to `output/pedidos.csv`. Exit `0` = all match. |
| CI | `.github/workflows/ci.yml` | On every push and pull request to `dev` or `main`: `pytest`, `ruff`, Docker build and a healthy `db`. |
| Specs | `openspec/` | One change per ticket, archived when the ticket is done. |

## What guards the quality

| What | Where |
|---|---|
| Tests (pytest) | `tests/`: one file per module, e.g. `tests/test_olist_etl.py` for the ETL and the grain checks, `tests/test_watch_inputs.py`, `tests/test_freshness.py`. Tests that need MySQL are skipped when it is not reachable. |
| Lint (ruff) | CI job `lint` |
| Docker build | CI job `docker` |
| Grain checks | `validate_grain`, on every ETL run |
| KPI cross-check | `scripts/crosscheck_dashboard.py` |

## Status

| Part | Ticket | State |
|---|---|---|
| Load Kaggle files into MySQL, config | T12, T13 | done |
| The 3 SQL queries | T14, T16, T17 | done |
| `extract`, `transform`, `build_datasets` | T18 | done |
| `validate_grain` (8 checks) | T19 | done |
| `main.py`, error handling, CSV writing | T20 | done |
| Dashboard (KPIs, charts, filters, map, delivery tab, summary table) | T23 to T33, T37 to T39 | done |
| Watcher: rerun the pipeline when the 9 input CSV change | T81 | done (`scripts/watch_inputs.py`) |
| Docker `watcher` service | T82 | done (`docker-compose.yml`, profile `tools`) |
| Dashboard "Data as of", banner and refresh | PR #178 | done (`dashboard/freshness.py`) |
| First real CSV files, dashboard on real data, cross-check | T21, T34 | done (`scripts/crosscheck_dashboard.py`) |
| README: ETL and automation explanation | T22 | done |
| End-to-end test: new data updates the dashboard | T84 | planned (can start: the new data now exists, T85) |
| Mock orders on top of the real Kaggle CSV (~50 new orders) | T85 | done (`scripts/make_mock_orders.py`) |
| Clean-clone test, final README review | T35, T36 | done |

## Run it

- Dashboard: `docker compose up dashboard`, then open http://localhost:8501.
- Tests: `uv run pytest`. Lint: `uv run ruff check src tests dashboard scripts main.py`.
- Real ETL: `docker compose run --rm etl`, or from your machine `uv run python main.py` with `DB_HOST=localhost` and `DB_PORT=3307` in `.env` (the `etl` service always uses `DB_HOST=db` and `DB_PORT=3306` inside Docker; one-run forms for macOS and PowerShell are in the README, step 6). Exit code `0` = success, `1` = failure.
- Watcher: `docker compose --profile tools up -d watcher`.
