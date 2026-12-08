# Olist Automation: MySQL → Python → Dashboard

One command extracts and validates data from a MySQL database (Olist marketplace), writes ready-to-use CSV files, and an interactive Streamlit dashboard reads them. No manual step in any external tool: if the data changes, run it again and everything updates.

**Flow:** Kaggle CSV → MySQL → Python ETL (3 SQL queries + 8 checks) → CSV (`output/`) → Streamlit dashboard. An optional **watcher** reruns everything by itself when the input files change, and the dashboard shows a "New data is available" banner.

> The original assignment text (in Spanish) is kept in [`BRIEFING.md`](BRIEFING.md). **New to the project?** Read [`docs/architecture.md`](docs/architecture.md) next to the diagram [`docs/architecture-full.mmd`](docs/architecture-full.mmd): it explains each block and each file in under 10 minutes.

## Table of contents
1. [What the project asks for](#1-what-the-project-asks-for)
2. [Team and board](#2-team-and-board)
3. [Dataset](#3-dataset)
4. [Grain](#4-grain)
5. [Datasets and CSV contract](#5-datasets-and-csv-contract)
6. [KPIs](#6-kpis)
7. [Grain validation](#7-grain-validation)
8. [Project structure](#8-project-structure)
9. [Installation and usage](#9-installation-and-usage)
10. [Automation process](#10-automation-process)
11. [Team conventions](#11-team-conventions)

---

## 1. What the project asks for

**Goals**
- Automate data extraction from MySQL.
- Generate **3 or more** processed datasets as CSV.
- Build an interactive dashboard that reads those CSV files.
- Document and structure the project so anyone can run it.

**Analysis axes** (one chart each)
- Customers and purchase patterns
- Geographic distribution of revenue (Brazilian states and cities)
- Time trends of orders, payments and delivery times
- Key sellers and categories

**Deliverables**
- GitHub repository.
- Streamlit dashboard with **at least 4 KPIs** on top, **at least 4 charts** covering the 4 axes, and **at least 2 interactive filters** (e.g. year and state).
- Documentation: this README (installation, usage, grain, KPIs, CSV contract) and the explanation of the automation process.

**Evaluation criteria:** automated environment, team management, dataset evaluation (**the grain is defined, respected and validated**), dynamic interfaces.

**Deadline:** Friday (1 week project).

## 2. Team and board

| Person | Responsibility |
|---|---|
| Charlotte | Pipeline (SQL, ETL, grain validation, `main.py`) and Docker |
| Manon | Dashboard (KPIs, charts, filters) |
| Leandro | Role to be defined. |

Tickets: [project board](https://github.com/orgs/IA-P1-BCN/projects/64). User stories are `[US]`, tasks are `Txx` (same number as the issue).

## 3. Dataset

[Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce): 99,441 orders between 2016 and 2018 from a Brazilian marketplace. License CC BY-NC-SA 4.0 (non-commercial, attribution to Olist). The raw Kaggle files go in `kaggle/` and are **never committed**.

MySQL tables (names are mandatory so both of us work the same way):

| Table | Rows | One row is |
|---|---:|---|
| `customers` | 99,441 | a customer **per order** (`customer_id`); the real person is `customer_unique_id` |
| `orders` | 99,441 | an order |
| `order_items` | 112,650 | an item inside an order (price and freight) |
| `order_payments` | 103,886 | a payment (an order can have several) |
| `order_reviews` | 99,224 | a review |
| `products` | 32,951 | a product |
| `sellers` | 3,095 | a seller |
| `geolocation` | 1,000,163 | a geographic point (many per zip code) |
| `categoria_traduccion` | 71 | a category (Portuguese and English names) |

The CSV → table mapping and the loading script are in [`BRIEFING.md`](BRIEFING.md).

## 4. Grain

The **grain** is what exactly **one row** of a table represents. Rule: before writing a query, complete the sentence *"each row of my result is one ___"*.

> **The grain trap.** An order can have several items, several payments and several reviews. Joining `orders` with `order_items`, `order_payments` and `order_reviews` without aggregating first repeats each order, and revenue is inflated by about **26 %**. In an automated ETL the mistake repeats on **every run** and nobody notices. That is why the ETL validates the grain by itself ([section 7](#7-grain-validation)).

Our approach: aggregate items, payments and reviews **to the grain of the dataset before joining**.

## 5. Datasets and CSV contract

We generate **3 CSV files** in `output/`, one SQL query each in `queries/`.

> This is the contract between the pipeline and the dashboard. A column renamed here must be announced to the other person.

### 5.1 `pedidos.csv`: one row = one **order** (`order_id`)
Main dataset: the 4 required KPIs and the time, geography and customers axes.

| Column | Type | Description |
|---|---|---|
| `order_id` | string | Order id. **Unique key.** |
| `customer_unique_id` | string | The real customer (not `customer_id`, which is per order) |
| `customer_state` | string | Customer state (2 letters) |
| `purchase_date` | date | Purchase date |
| `purchase_year` | int | Year of purchase |
| `purchase_month` | int | Month of purchase (1-12) |
| `order_status` | string | Order status (delivered, canceled, ...) |
| `payment_total` | float | Sum of all payments of the order (BRL), aggregated before joining. NULL if the order has no payment row |
| `delivery_days` | int, nullable | Days from purchase to delivery; empty if not delivered |
| `is_late` | int 0/1, nullable | 1 if delivered after the estimated date; empty if not delivered |
| `review_score` | float, nullable | Average review score of the order |

No filter on `order_status`: all 99,441 orders are kept, so revenue can be checked against payments.

### 5.2 `vendedores.csv`: one row = one **seller** (`seller_id`)
Sellers axis.

| Column | Type | Description |
|---|---|---|
| `seller_id` | string | Seller id. **Unique key.** |
| `seller_state` | string | Seller state |
| `n_orders` | int | Distinct orders containing the seller's items |
| `n_items` | int | Items sold |
| `revenue` | float | Sum of item `price` (no freight) |
| `avg_review_score` | float, nullable | Average score of the orders of this seller |

### 5.3 `catalogo_productos.csv`: one row = one **sold item** (`order_id` + `order_item_id`)
Categories axis. It contains year and state, so the dashboard filters apply.

| Column | Type | Description |
|---|---|---|
| `order_id` | string | Order id. **Unique key with `order_item_id`.** |
| `order_item_id` | int | Item number inside the order |
| `category_en` | string | Product category in English (from `categoria_traduccion`; else the Portuguese name, else `unknown`, see 5.5) |
| `seller_id` | string | Seller of the item |
| `price` | float | Item price (BRL) |
| `freight_value` | float | Shipping cost paid by the customer for the item |
| `purchase_year` | int | Year of purchase |
| `customer_state` | string | Customer state |

### 5.4 Things to remember
- `vendedores.revenue` and the revenue of `catalogo_productos` are sums of item `price` (no freight, no vouchers). They **differ** from `payment_total` in `pedidos`. This is expected.
- Customer analysis (new vs repeat customers, orders per customer) is computed in the dashboard by grouping `pedidos` by `customer_unique_id`.
- **Filters and `vendedores`:** `vendedores` has no year or customer state column, so the dashboard filters cannot apply to it. The top-sellers chart is built from `catalogo_productos` grouped by `seller_id` (it has `purchase_year` and `customer_state`). The dashboard computes the seller KPIs from `catalogo_productos` too, so they follow the filters; `vendedores.csv` stays the seller-grain file for other uses.

### 5.5 Null and missing-value rules
- `pedidos.payment_total` is NULL (empty in the CSV) for an order with no payment row: a missing payment is not a free order. Olist has 1 such order. An order whose payments sum to 0 (vouchers) stays at 0.
- `pedidos.review_score` and `vendedores.avg_review_score` are NULL when there is no review (we do not invent a score).
- `pedidos.delivery_days` and `pedidos.is_late` are NULL when the order is not delivered.
- `catalogo_productos.category_en` is never NULL: English name, else Portuguese name, else `'unknown'` (some products have no category and 2 categories have no translation).
- `vendedores.avg_review_score` counts each (seller, order) pair once: one score per order first, then the mean over distinct (seller, order) pairs. Joining reviews straight to items would repeat orders (same grain trap as section 4).

## 6. KPIs

**Required** (all computed from `pedidos`, so they stay consistent):

| KPI | Calculation |
|---|---|
| Total revenue | sum of `payment_total` (NULL is skipped) |
| Number of orders | number of rows |
| Average ticket | total revenue / number of orders **with a payment** (`payment_total` not NULL) |
| % late deliveries | mean of `is_late` over delivered orders |

**Optional**

| CSV | KPI | Calculation |
|---|---|---|
| `pedidos` | Average delivery time | mean of `delivery_days` |
| `pedidos` | Average review score | mean of `review_score` |
| `pedidos` | Unique customers | distinct `customer_unique_id` |
| `pedidos` | % repeat customers | customers with 2+ orders / unique customers |
| `pedidos` | % canceled orders | orders with `order_status = canceled` / all orders |
| `pedidos` | Monthly revenue growth | revenue of the month / revenue of the previous month |
| `catalogo_productos` | Active sellers | distinct `seller_id` with at least one item in the selection (same as the rows of `vendedores` with no filter) |
| `catalogo_productos` | Average revenue per seller | mean over sellers of the sum of `price` by `seller_id` (= mean of `vendedores.revenue` with no filter) |
| `catalogo_productos` | Top-10 sellers revenue share | revenue of the 10 best sellers / total seller revenue, from the sum of `price` by `seller_id` |
| `catalogo_productos` | Revenue per category | sum of `price` by `category_en` |
| `catalogo_productos` | Average item price | mean of `price` |
| `catalogo_productos` | Freight share | sum of `freight_value` / sum of `price` |
| `catalogo_productos` | Items per order | number of rows / distinct `order_id` |

## 7. Grain validation

The ETL runs these checks **on every execution** and stops with a clear message (no CSV written) if one fails:

1. None of the 3 datasets is empty.
2. Each dataset has exactly the columns of the contract ([section 5](#5-datasets-and-csv-contract)), in the same order.
3. `order_id` is unique in `pedidos`.
4. `seller_id` is unique in `vendedores`.
5. (`order_id`, `order_item_id`) is unique in `catalogo_productos`.
6. Fewer than 1% of orders have an empty `payment_total` (a load without payments would show up here).
7. `SUM(payment_total)` in `pedidos` equals `SUM(payment_value)` in `order_payments`.
8. `SUM(price)` in `catalogo_productos` and `SUM(revenue)` in `vendedores` both equal `SUM(price)` in `order_items` (an item lost by a join would lower seller and category revenue).

Sums are compared in whole **cents**, so float rounding never causes a false failure.

## 8. Project structure

```
P4_Data_Automation/
├── main.py                    Runs the ETL (generates the CSV files)
├── src/
│   ├── __init__.py
│   ├── olist_ETL.py           Extraction, validation and transformation
│   └── config.py              Configuration read from .env
├── queries/
│   ├── pedidos.sql
│   ├── vendedores.sql
│   └── catalogo_productos.sql
├── output/                    CSV files generated by the ETL (git-ignored)
├── dashboard/                 Streamlit dashboard (reads output/*.csv, never MySQL)
│   ├── app.py                 The page: loading, filters, layout, 3 tabs
│   ├── kpis.py                KPI calculations
│   ├── charts.py              Chart data and Plotly figures, map of Brazil
│   ├── delivery.py            Data and charts of the "Delivery and satisfaction" tab
│   ├── tables.py              State summary table and CSV export
│   ├── freshness.py           "Data as of" date and detection of rewritten CSV files
│   ├── mock_data.py           Writes fake CSV files to work without MySQL
│   ├── assets/                brazil_states.geojson (map shapes), the film
│   └── README.md              Dashboard guide
├── scripts/
│   ├── load_olist.py          Loads the Kaggle CSV files into MySQL
│   ├── make_mock_orders.py    Adds ~50 mock orders to a copy of the 9 Kaggle files (demo of new data)
│   ├── watch_inputs.py        Reruns the load and the ETL when the 9 input CSV change
│   └── crosscheck_dashboard.py  Compares the dashboard KPIs with raw SQL on MySQL
├── tests/                     pytest, one file per module
├── docs/
│   ├── architecture.md        How the project works, step by step
│   └── architecture-full.mmd  The architecture diagram (Mermaid)
├── openspec/                  Specs and changes, one per ticket
├── .github/workflows/ci.yml   CI: tests, ruff, Docker build
├── .streamlit/config.toml     Dashboard theme
├── kaggle/                    The 9 raw Olist CSV files (git-ignored, you create it)
├── Dockerfile                 One image for the ETL, the watcher and the dashboard
├── docker-compose.yml         Services: db (MySQL), etl, watcher, dashboard
├── .dockerignore              Files kept out of the Docker image
├── pyproject.toml             Dependencies (managed with uv)
├── uv.lock                    Exact pinned versions (commit it)
├── .env.example               Copy to .env (never commit .env)
├── BRIEFING.md                Original assignment
└── README.md
```

## 9. Installation and usage

### Why Docker and uv
Everyone runs the **same versions** of Python, the libraries and MySQL, and nothing is installed on your machine except Docker. Dependencies are managed with [uv](https://docs.astral.sh/uv/) (not pip): `pyproject.toml` lists them and `uv.lock` pins the exact versions.

MySQL runs **inside a container**: you do not install it. Each person has **their own local database**; nothing is shared.

### Prerequisites
- Git
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), **installed and running** (check with `docker info`)

### Step by step

**1. Clone the repository and go to `dev`**
```bash
git clone https://github.com/IA-P1-BCN/P4_Data_Automation_Charlotte-Manon.git
cd P4_Data_Automation_Charlotte-Manon
git switch dev
```

**2. Create your `.env`**
```bash
cp .env.example .env
```
Open `.env` and choose a simple `DB_PASSWORD`. This is the password MySQL will be created with; you pick it, you do not retrieve it from anywhere. `.env` is git-ignored: **never commit it** (only `.env.example` is committed).

| Variable | Value | Meaning |
|---|---|---|
| `DB_HOST` | `localhost` | MySQL as seen from your machine. Inside Docker the `etl` service overrides it with `db`, so one `.env` works for both |
| `DB_PORT` | `3307` | MySQL port as seen from your machine (inside Docker the `etl` service uses `3306`) |
| `DB_USER` | `root` | |
| `DB_PASSWORD` | your choice | Set at the **first** creation of the database |
| `DB_NAME` | `olist` | Database created automatically |

**3. Build the image** (installs the libraries from `uv.lock`)
```bash
docker compose build dashboard
```

**4. Start MySQL**
```bash
docker compose up -d db
docker compose ps
```
Wait until `db` shows `healthy` (10 to 20 seconds). On the very first start, `healthy` can appear a few seconds before MySQL accepts connections (it restarts once to finish its set-up): if the next command says it cannot connect, wait 10 seconds and run it again. To check the connection:
```bash
docker compose exec db mysql -uroot -p
```
Enter your `DB_PASSWORD`, then `SHOW DATABASES;` must list `olist`. Leave with `exit`. MySQL is also reachable from your machine (MySQL Workbench, etc.) on `localhost:3307`.

**5. Load the Olist data**
1. Download the dataset from Kaggle and unzip it into a `kaggle/` folder at the root of the project (it does not exist after a clone: create it; it is git-ignored). The 9 CSV files must sit directly in `kaggle/`, not in a subfolder.
2. Run the loading script (about 1 to 2 minutes; it drops and recreates the 9 tables, so it is safe to re-run, but any index or key added by hand to these tables is lost: add them in a script or a `queries/` file you can replay):
   ```bash
   docker compose run --rm etl python -m scripts.load_olist
   ```
3. Check: `SELECT COUNT(*) FROM orders;` returns 99,441.

To reload automatically when these files change, see [Data freshness](#data-freshness) after step 8.

**6. Generate the CSV files**
```bash
docker compose run --rm etl
```
You should see one `wrote ... .csv (N rows)` line per file, then `3/3 CSV generated`. The command exits with code `0`. On a problem it prints one `ERROR: ...` line and exits with code `1` (see Troubleshooting); no CSV is written if a grain check fails.

Without Docker, from your machine: with `DB_HOST=localhost` and `DB_PORT=3307` in `.env` (step 2), just run `uv run python main.py`. If your `.env` still says `DB_HOST=db`, set them for one run only:
- macOS / Linux: `DB_HOST=localhost DB_PORT=3307 uv run python main.py`
- Windows PowerShell: `$env:DB_HOST='localhost'; $env:DB_PORT='3307'; uv run python main.py` (the values stay set in that PowerShell window)

**7. Open the dashboard**
```bash
docker compose up dashboard
```
Then open http://localhost:8501 (it shows the dashboard of the CSV files in `output/`). Stop with `Ctrl+C`.

**8. Stop everything**
```bash
docker compose down        # stops the containers, keeps the database
docker compose down -v     # also DELETES the database (data loaded in MySQL is lost)
```

### Data freshness

The watcher reruns the load and the ETL whenever the 9 input CSV change, so `output/*.csv` (and the dashboard) stay up to date.

**Start it (Docker):**
```bash
docker compose --profile tools up -d watcher
```
It checks the 9 files every 5 seconds and starts a run when they have been unchanged for 3 seconds. It watches `kaggle/` by default. To watch another folder (for example the mock dataset), set `INPUT_DIR` on the host:
```bash
INPUT_DIR=./path/to/mock docker compose --profile tools up -d watcher
```
(or put `INPUT_DIR=...` in `.env`). The folder is mounted read-only.

**Read its logs:**
```bash
docker compose logs -f watcher
```
You see `watching ...`, then each run (load, then ETL) and any `ERROR: ...` line. If a run fails, the watcher waits for the files to change before trying again. Stop it with `docker compose stop watcher`.

**Without Docker:** `DB_HOST=localhost DB_PORT=3307 uv run python -m scripts.watch_inputs` (Ctrl+C to stop).

**Check that it works:**
1. Start the watcher and wait for the first run to end (`3/3 CSV generated` in the logs).
2. In another terminal, modify an input file, for example `touch kaggle/olist_orders_dataset.csv`.
3. About 10 seconds later the logs show a new run (load, then ETL) and the files in `output/` have a new date. The dashboard shows a "New data is available" banner within 30 seconds; click "Refresh now" (or the "Refresh data" button) to see the new figures.

**Try it with new data (mock orders).** To see the whole chain react to *new* rows, not just a `touch`, generate a copy of the 9 Kaggle files with about 50 extra mock orders:
```bash
docker compose run --rm --no-deps -v ./scripts:/app/scripts -v ./kaggle_update:/app/kaggle_update etl python -m scripts.make_mock_orders --out /app/kaggle_update
```
This writes `kaggle_update/` (git-ignored): the real rows unchanged, then the new ones (ids start with `mock-`) in `olist_orders`, `olist_order_items`, `olist_order_payments`, `olist_order_reviews` and `olist_customers`; the 4 other files are copied as they are. The orders are dated in the last busy month of the data (August 2018) and reuse real products, sellers and prices. Start the watcher on that folder (`INPUT_DIR=./kaggle_update docker compose --profile tools up -d watcher`), or copy the 9 files over `kaggle/` while it watches `kaggle/`: after a run the dashboard shows the new orders and a yellow "Mock data" banner (it detects the `mock-` ids). The original `kaggle/` files are never changed. Same seed, same orders (`--seed`, `--orders` to change them).

If the ETL fails (for example a grain check), the old `output/*.csv` stay untouched, the error is in `docker compose logs watcher`, and the watcher waits for the files to change before trying again. If the load fails midway, MySQL is left half replaced (the tables are replaced one by one) while `output/` still holds the previous CSV: fix the input files (any change, even `touch` on one file, makes the watcher run the whole load and ETL again).

### Troubleshooting
- **`ERROR 1045 Access denied for user 'root'`**: MySQL keeps the password it was **first created** with, stored in a Docker volume. Changing `DB_PASSWORD` afterwards has no effect. Either use the old password, or recreate the database with `docker compose down -v` (it erases the data, so you must reload Olist).
- **`ERROR: Configuration error. Missing environment variables: ...`** (from `python main.py`): fill the named variable in `.env` (see `.env.example`). The same `Configuration error.` prefix also appears for a wrong value, for example `DB_PORT must be a number, got 'abc'`: fix that value in `.env`.
- **`ERROR: Cannot reach MySQL.`**: start the database (`docker compose up -d db`). Running `python main.py` on your machine with `DB_HOST=db` fails with "Unknown MySQL server host 'db'": `db` only exists inside Docker: set `DB_HOST=localhost` and `DB_PORT=3307` in `.env` (`docker compose run --rm etl` always uses `db`, whatever `.env` says).
- **`ERROR: Validation failed, no CSV written.`**: a grain check failed (the 8 checks of [section 7, Grain validation](#7-grain-validation)); the message says which one and by how much.
- **`ERROR: The database query failed. Is Olist loaded?`**: MySQL answers but a table is missing: load the data (steps 1 to 5 above).
- **`ERROR: Invalid database settings.`**: `DB_*` in `.env` cannot be turned into a connection URL (a typo, or a password with special characters): check the values.
- **`ERROR: Cannot write the CSV files ...`**: a file of `output/` is open in another program (Excel, for example), or the folder is not writable. Close it and run again: the old CSV files are kept, the 3 files are replaced only when all 3 were written.
- **`ERROR: Unexpected error (...)`**: any other problem, shown as one line (type and message); send it to the pipeline owner.
- **Port 8501 or 3307 already in use**: stop the other program, or change the port after `127.0.0.1:` in `docker-compose.yml`. Both ports are open on your machine only, not on the network.
- **Running Python directly on your machine** (outside Docker, with `uv sync` then `uv run ...`): set `DB_HOST=localhost` and `DB_PORT=3307` in `.env`.

### Working with dependencies
Add a library with `uv add <package>`, then commit `pyproject.toml` **and** `uv.lock` together. Rebuild the image with `docker compose build`.

## 10. Automation process

The whole pipeline is one command, `docker compose run --rm etl` (it runs `python main.py`), and goes in one direction:

```
MySQL (Olist loaded)  →  queries/*.sql  →  validation  →  output/*.csv  →  dashboard
```

1. **Extract.** `main.py` connects to MySQL with the `DB_*` values of `.env` and runs the 3 SQL files of `queries/` (`pedidos.sql`, `vendedores.sql`, `catalogo_productos.sql`). Each query returns one table at the grain of [section 4](#4-grain) and applies the null rules of [section 5.5](#55-null-and-missing-value-rules) (for example `COALESCE` for `category_en`).
2. **Transform.** `src/olist_ETL.py` only does light typing: dates become real dates, and `delivery_days` and `is_late` keep their NULLs as integers.
3. **Validate.** The grain and contract checks of [section 7](#7-grain-validation) run on every execution, **before anything is written**. They protect the KPIs: a duplicated key or a payment total that does not match `order_payments` would silently inflate revenue, so the ETL stops instead of producing wrong numbers.
4. **Load.** The 3 files are first written to a temporary folder inside `output/`, then moved into place together. If a write fails, the previous CSV files are left untouched, so the dashboard never sees a mix of old and new files.
5. **Report.** `main.py` prints one `wrote ... .csv (N rows)` line per file and `3/3 CSV generated`, and exits with code `0`.

**When something fails.** `main.py` prints one `ERROR: ...` line (never a stack trace) and exits with code `1`. If a grain check fails, no CSV is written and the existing ones stay as they were. Each message is explained in [Troubleshooting](#troubleshooting).

**Rerun it by itself.** The optional watcher (`scripts/watch_inputs.py`, Docker service `watcher`) runs steps 1 to 4 again when the 9 input CSV change: load into MySQL, then the ETL, with the same checks. A failed run leaves `output/` untouched and is not retried until the files change ([Data freshness](#data-freshness)).

**How the dashboard gets new data.** The dashboard only reads `output/*.csv`; it never queries MySQL. It keeps each file in memory (`@st.cache_data`) with the file's last-modified time as part of the cache key, so a rewritten file is re-read on the next run of the page. The page shows **"Data as of ..."** (UTC, the latest file date) with a **Refresh data** button, and checks the files every 30 seconds: when they changed it shows a **"New data is available"** banner with a **Refresh now** button. To refresh after new data:

1. Run `docker compose run --rm etl` (or let the watcher do it).
2. Click **Refresh now** (or reload the page). No restart of the `dashboard` container is needed.

**Cross-check.** `docker compose run --rm -v ./dashboard:/app/dashboard etl python -m scripts.crosscheck_dashboard` recomputes 6 dashboard KPIs from raw SQL on the Olist tables and compares them with the dashboard figures (exit code `0` = all match).

## 11. Team conventions

- One branch per task (`feat/...`, `docs/...`) created from `dev`; never commit directly to `dev` or `main`.
- Every pull request targets `dev` and needs **one approval** from the other teammate before merging.
- Conventional Commits (`feat:`, `fix:`, `docs:`, `ci:`).
- Pull requests include `Closes #<issue>` so the board moves the ticket automatically.
- Secrets never go to Git: only `.env.example` is committed.
