# Dashboard

Streamlit dashboard that reads the 3 CSV files in `output/` (CSV contract: main README, section 5) and shows the marketplace's KPIs and charts, with two sidebar filters.

Files: `app.py` (page, loading, filters), `kpis.py` (KPI calculations), `charts.py` (chart data and Plotly figures), `tables.py` (summary table and CSV export), `delivery.py` (data and charts of the delivery tab), `mock_data.py` (invented CSVs for development). `kpis.py`, `charts.py`, `delivery.py` and `tables.py` have no Streamlit code, so they are unit-tested.

## Run it

**With Docker (recommended)**, from the project root, once `.env` exists and the ETL has written the CSVs (main README, section 9, "Installation and usage"):

```bash
docker compose up dashboard
```

Then open http://localhost:8501. Stop with `Ctrl+C`.

**Without MySQL**, to work on the dashboard with invented data (a yellow banner says the data is mock):

```bash
docker compose run --rm --no-deps -v ./dashboard:/app/dashboard etl python dashboard/mock_data.py
docker compose up dashboard
```

**Locally, without Docker** (needs `uv`; not verified on every machine):

```bash
uv sync
uv run streamlit run dashboard/app.py
```

If a CSV is missing from `output/`, the page says so and shows the commands to create it.

**After the ETL writes new CSVs**, reload the page: the CSVs are cached by file modification time, so rewritten files are re-read automatically. After editing a `dashboard/*.py` file, run `docker compose restart dashboard` (a stale module can raise an `ImportError`).

## KPIs

Two rows of 4 at the top, computed on the filtered orders (hover the `?` on a card for its definition): **Total revenue**, **Orders**, **Average ticket**, **Late deliveries** (share of delivered orders), **Average delivery time**, **Average review score**, **Unique customers**, **Repeat customers** (share with 2 or more orders). Definitions: main README, section 6.

Each figure is a bordered card with a small monthly trend (without the thin first and last months of the data; hidden under 3 months, and for repeat customers, which means nothing inside one month). With **exactly one year selected**, the card also shows the change against the previous year, on the months both years have: the first and last years of the Olist data are partial, so whole years cannot be compared. Shares (late deliveries, repeat customers) change in points, the other figures in %; for late deliveries and delivery time a rise is shown in red. With no year, several years, or a previous year with fewer than 3 usable months (2017 against 2016), no change is shown rather than a misleading one. A sentence at the top of the page sums up revenue and late deliveries for the current selection.

The look (colours, corner radius, heading font, light and dark) is set in `.streamlit/config.toml`, from the same palette as the charts. After editing it, rebuild: `docker compose up --build dashboard`.

3 more **seller KPIs** (active sellers, average revenue per seller, top-10 sellers revenue share) sit above the seller charts, see "Top sellers and categories" below. They are computed from the sold items of `catalogo_productos.csv`, so they follow the year and state filters (with no filter they equal the `vendedores.csv` figures).

## Charts

Each chart has a "See the figures" expander with the numbers behind it, and its title states the insight for the current selection.

| Section | One line | Source |
|---|---|---|
| Customers and purchase patterns | Share of customers vs share of revenue for one-time and repeat customers. | `pedidos` |
| Revenue by state | Revenue per customer state, the top 3 highlighted with their share. | `pedidos` |
| Orders and revenue over time | Monthly revenue line with the busiest month marked and the year-over-year growth in the title. | `pedidos` |
| Top sellers | The 10 sellers with the most revenue (sum of item `price`). | `catalogo_productos` |
| Top categories | The 10 categories with the most revenue; items without a category count as `unknown`. | `catalogo_productos` |

### Delivery and satisfaction tab

The page has three tabs: **Overview** (everything above), **Delivery and satisfaction** and **Film** (see below). The filters and the key figures apply to the first two. The tab shows, for delivered orders (columns `is_late`, `delivery_days`, `review_score`, `customer_state` of `pedidos`):

| View | What it shows |
|---|---|
| Review score | Average score on time vs late, and by delivery-time band (up to 7, 8 to 14, 15 to 21, 22 days or more). The title states the gap. Orders without a review are left out and counted. |
| Late rate by state | The 10 states with the highest share of late deliveries, against the rate of all states. States with fewer than 100 delivered orders are left out and counted (`MIN_STATE_ORDERS`; 100 confirmed on the real data: 3 of 27 states are left out, and the other 24 have a late rate known within ±4 points). |
| Late orders | The number of late orders in those same states, in the same order. |

A selection with fewer than 30 delivered orders with a review, or with no order on time or none late, shows a message instead of the score charts. The mock data is built so that late orders score lower and several states pass the 100-order threshold.

### Map of Brazil

Under the revenue-by-state bars, a map colours each state by revenue (darker = more). The map follows the year filter only, so every state with data stays clickable. **Click a state to add it to (or remove it from) the "Customer state" filter**; the map and the sidebar always show the same selection, and the states outside it are faded. The **Clear the state selection** button under the map empties it. A grey state has no order in the selected years and ignores clicks: if a selected state turns grey after you change the year, remove it in the sidebar or with the Clear button. Borders: `dashboard/assets/brazil_states.geojson` (state outlines from [click_that_hood](https://github.com/codeforamerica/click_that_hood), MIT licence, file `public/data/brazil-states.geojson`; we kept only the state code and name and rounded the coordinates to 2 decimals), so the map works offline.

### Summary table and downloads

"Summary by state" lists, per customer state of the selection, orders, revenue, average ticket, late deliveries, delivery time and review score. Click a column header to sort; the table shows all states without scrolling and the late-deliveries column has a bar, so the worst states stand out. Two buttons download CSVs that follow the filters: the table as shown, and the filtered orders row by row. The orders file has every column of `pedidos.csv`, including the pseudonymous `customer_unique_id` (the Olist customer id, not a name or an address).

### Film tab

Plays `dashboard/assets/where-the-parcels-go.mp4`, an 88-second narrated film of the findings on a 3D map of Brazil. It is a recording of all orders from 2016 to 2018, so **it does not follow the filters or new data**. If the file is missing, the tab says so and the rest of the page works.

## Filters

The sidebar has two filters: **purchase year** and **customer state**. Leaving a filter empty means "all".

- They apply to `pedidos.csv` (KPIs, customers, states and time charts) and `catalogo_productos.csv` (top sellers and categories charts), which both have `purchase_year` and `customer_state`.
- `vendedores.csv` has no purchase year or customer state, so the seller KPIs are computed from `catalogo_productos.csv` instead (same seller revenue, see main README section 5.4) and follow the filters.
- **Reset filters** (sidebar button, disabled when nothing is selected) clears both filters at once.
- The active filters are repeated in one line under the title (`Filters: 2017 · SP, RJ`), because the sidebar can be collapsed.
- The filters live in the URL: `?year=2017&state=SP&state=RJ` opens the dashboard on that view, so a view can be shared by copying the address. A value that is not in the data is ignored.

## Top sellers and categories

Two bar charts of the **top 10** by revenue (sum of item `price`, no freight), built from `catalogo_productos.csv`, so they follow the year and state filters. Seller ids are shortened to 8 characters on the axis (full id in the tooltip); items without a category are grouped as `unknown`.

Above them, three **seller KPIs** (active sellers, average revenue per seller, top-10 sellers revenue share), computed from the same filtered items: a seller counts as active when it sold at least one item in the selection.

## Tests

The KPI calculations (`kpis.py`), the chart preparation (`charts.py`) and the summary table (`tables.py`) are covered by `tests/test_kpis.py`, `tests/test_charts.py` and `tests/test_tables.py`. `pytest` is in the `dev` dependency group, which the Docker image leaves out, so run them in a throwaway container from the project root:

```bash
docker compose run --rm -v .:/app -e UV_PROJECT_ENVIRONMENT=/tmp/venv dashboard uv run pytest
```

Lint (import order and line length 120, configured in `pyproject.toml`):

```bash
docker compose run --rm -v .:/app dashboard uv tool run ruff check dashboard tests src main.py
```
