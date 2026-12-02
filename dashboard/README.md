# Dashboard

Streamlit dashboard that reads the 3 CSV files in `output/` (see the CSV contract in the main README, section 5).

> Full guide (how to run, what each KPI and chart shows) comes with task T31.

## Filters

The sidebar has two filters: **purchase year** and **customer state**. Leaving a filter empty means "all".

- They apply to `pedidos.csv` (KPIs, customers, states and time charts) and `catalogo_productos.csv` (top sellers and categories charts), which both have `purchase_year` and `customer_state`.
- They do **not** apply to `vendedores.csv`: a seller has no purchase year or customer state, so seller KPIs always cover all years and states.

## Top sellers and categories

Two bar charts of the **top 10** by revenue (sum of item `price`, no freight), built from `catalogo_productos.csv`, so they follow the year and state filters. Seller ids are shortened to 8 characters on the axis (full id in the tooltip); items without a category are grouped as `unknown`.

Above them, three **seller KPIs** from `vendedores.csv` (active sellers, average revenue per seller, top-10 sellers revenue share). They are **not filtered**: they always cover all years and states.

## Tests

The KPI calculations (`kpis.py`) are covered by `tests/test_kpis.py`. `pytest` is in the `dev` dependency group, which the Docker image leaves out, so run them in a throwaway container from the project root:

```bash
docker compose run --rm -v .:/app -e UV_PROJECT_ENVIRONMENT=/tmp/venv dashboard uv run pytest
```
