# How the project works

Read this page next to the diagram. Goal: understand the whole project in under 10 minutes.

The diagram is in two parts (steps 1 to 3, then steps 4 and 5), so each image stays readable.

**Part 1: from the raw data to checked tables**

![Architecture, part 1: steps 1 to 3](architecture-pipeline.png)

**Part 2: from the CSV files to the screen**

![Architecture, part 2: steps 4 and 5](architecture-dashboard.png)

Sources: [`architecture-pipeline.mmd`](architecture-pipeline.mmd) and [`architecture-dashboard.mmd`](architecture-dashboard.mmd) (Mermaid; paste them in https://mermaid.live to zoom or edit).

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
| `docker-compose.yml` | Starts the `db` service (MySQL 8.4). On your machine it is reachable on port **3307**. |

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

`validate_grain` is the safety net (ticket T19). It runs 4 checks on every run:

1. `order_id` is unique in `pedidos`.
2. `seller_id` is unique in `vendedores`.
3. (`order_id`, `order_item_id`) is unique in `catalogo_productos`.
4. `SUM(payment_total)` in `pedidos` equals `SUM(payment_value)` in the `order_payments` table (difference allowed: 1 cent). If `order_payments` is empty it also raises an error.

When a check fails the message says **which** check and **by how much**, for example:
`revenue: SUM(payment_total) in pedidos is 35.00, SUM(payment_value) in order_payments is 30.00 (difference +5.00)`.
The caller must then stop **before** writing any CSV, so a wrong file never reaches the dashboard.

### Step 4. Write the 3 CSV files (`main.py`, not written yet)

`main.py` is **empty today** (ticket T20). It will be the single command of the project and do, in order: connect to MySQL, `build_datasets`, `validate_grain`, write `output/pedidos.csv`, `output/vendedores.csv`, `output/catalogo_productos.csv`, print `3/3 CSV generated`. On a connection error or a failed check it exits with a non-zero code.

Until it exists, `dashboard/mock_data.py` writes **fake** CSV files with the same columns (rows start with `mock-`), so the dashboard could be built in parallel. The dashboard shows a banner when it detects mock data.

> Important: today nothing calls `validate_grain` outside the tests. The safety net becomes real only when T20 wires it in.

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
| `main.py`, error handling, CSV writing | T20 | planned (OpenSpec written), no code yet |
| First real CSV files into the dashboard | T21, T34 | planned (OpenSpec written), no code yet |
| README: ETL and automation explanation | T22 | planned (OpenSpec written), no code yet |
| Dashboard | T23 to T33, T37 to T39 | done, on the mock data until T21 and T34 bring the real CSV files |

## Run it

- Dashboard: `docker compose up dashboard`, then open http://localhost:8501.
- Tests: `uv run pytest`. Lint: `uv run ruff check src tests dashboard scripts main.py`.
- Real ETL: `docker compose run --rm etl` (it will do something only once T20 is done).
