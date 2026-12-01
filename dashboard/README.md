# Dashboard

Streamlit dashboard that reads the 3 CSV files in `output/` (see the CSV contract in the main README, section 5).

> Full guide (how to run, what each KPI and chart shows) comes with task T31.

## Filters

The sidebar has two filters: **purchase year** and **customer state**. Leaving a filter empty means "all".

- They apply to `pedidos.csv` (KPIs, customers, states and time charts) and `catalogo_productos.csv` (top sellers and categories charts), which both have `purchase_year` and `customer_state`.
- They do **not** apply to `vendedores.csv`: a seller has no purchase year or customer state, so seller KPIs always cover all years and states.
