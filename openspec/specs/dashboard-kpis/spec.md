# dashboard-kpis Specification

## Purpose
Show the data the dashboard reads (from the 3 contract CSVs, or mock files while the ETL is not ready) and its key figures, so the page is usable and its numbers match README section 6.

## Requirements

### Requirement: Dashboard page structure
`dashboard/app.py` SHALL open with `streamlit run dashboard/app.py` (and through `docker compose up dashboard`) and lay out the page in the order the assignment asks for: title, KPI row, then one section per analysis axis (customers, geography, time, sellers and categories). Sections not implemented yet show a short placeholder naming their task.

#### Scenario: Page opens on the contract CSVs
- **WHEN** the 3 contract CSVs exist in `output/`
- **THEN** the page renders without error, with the title, the KPI section and the 4 axis sections in that order

### Requirement: Cached loading of each CSV with contract types
The dashboard SHALL load each CSV through its own loader decorated with `@st.cache_data`, applying the contract types (README section 5): `purchase_date` as a date, nullable integers (`delivery_days`, `is_late`) as nullable integers, ids and states as strings.

#### Scenario: Files are read once
- **WHEN** the user interacts with the page without the files changing
- **THEN** the CSVs are served from the cache, not read again

#### Scenario: New data is picked up
- **WHEN** a CSV in `output/` is rewritten (ETL run or mock regeneration) and the page is reloaded
- **THEN** the dashboard shows the new data without restarting Streamlit (the cache key includes the file's modification time)

### Requirement: Friendly message when data is missing
If one or more contract CSVs are missing from `output/`, the dashboard SHALL show which files are missing and how to generate them, and SHALL NOT show a Python error.

#### Scenario: Empty output folder
- **WHEN** `output/` has no CSV
- **THEN** the page lists the 3 missing files and gives the ETL command and the mock-data command, and stops there

### Requirement: Mock data banner
When the loaded data is mock data (ids starting with `mock-`, see T23), the dashboard SHALL show a visible warning that the figures are invented.

#### Scenario: Mock files loaded
- **WHEN** `pedidos.csv` contains `mock-` order ids
- **THEN** a warning banner says the data is mock data and disappears once the real CSVs replace them

### Requirement: The 4 required KPIs
The "Key figures" section SHALL show 4 `st.metric` computed from the filtered `pedidos`, as defined in README section 6:

| KPI | Calculation | Display |
|---|---|---|
| Total revenue | sum of `payment_total` | `R$ 1,234,567` |
| Orders | number of rows | `12,345` |
| Average ticket | total revenue / orders | `R$ 154.20` |
| Late deliveries | mean of `is_late` over delivered orders (rows where `is_late` is not empty) | `8.1 %` |

Each metric has a help tooltip giving its calculation.

#### Scenario: Values on the full data
- **WHEN** no filter is selected
- **THEN** the 4 values equal the calculations above on the whole `pedidos.csv`

#### Scenario: Values follow the filters
- **WHEN** the user selects years or states
- **THEN** the 4 values are recomputed on the filtered orders only

#### Scenario: No delivered order in the selection
- **WHEN** the filtered orders contain no delivered order
- **THEN** "Late deliveries" shows `—` instead of an error or `nan`

### Requirement: Optional customer and service KPIs
A second row SHALL show 4 optional KPIs from README section 6, computed from the same filtered `pedidos`: average delivery time (mean of `delivery_days`, in days), average review score (mean of `review_score`, out of 5), unique customers (distinct `customer_unique_id`), and repeat customers (customers with 2 or more orders / unique customers, in %). Empty values (NULL per README section 5.5) are left out of the means.

#### Scenario: Optional KPIs follow the filters
- **WHEN** filters are applied
- **THEN** the 4 optional values are recomputed on the filtered orders, and a mean with no value shows `—`

### Requirement: Mock CSVs follow the CSV contract exactly
A generator script SHALL write `pedidos.csv`, `vendedores.csv` and `catalogo_productos.csv` to `output/` with exactly the columns of README section 5, in the contract order, with the contract types, so the dashboard can be built before the ETL exists and later read the real files unchanged.

#### Scenario: Columns match the contract
- **WHEN** the generator has run
- **THEN** each of the 3 files has exactly the contract columns, in the contract order, and no other column

#### Scenario: Grain keys are unique
- **WHEN** the generator has run
- **THEN** `order_id` is unique in `pedidos`, `seller_id` is unique in `vendedores`, and (`order_id`, `order_item_id`) is unique in `catalogo_productos`

#### Scenario: Files are consistent with each other
- **WHEN** the generator has run
- **THEN** every `order_id` of `catalogo_productos` exists in `pedidos` with the same `purchase_year` and `customer_state`
- **AND** every `seller_id` of `catalogo_productos` exists in `vendedores`
- **AND** `vendedores.n_orders`, `n_items` and `revenue` equal the counts and sum of `price` of that seller's rows in `catalogo_productos`

### Requirement: Mock data follows the null and missing-value rules
The mock files SHALL include the edge cases of README section 5.5, so the dashboard handles them before real data arrives.

#### Scenario: Null rules are represented
- **WHEN** the generator has run
- **THEN** at least one order has `payment_total` = 0, and none has it empty
- **AND** at least one order has an empty `review_score`
- **AND** every order whose `order_status` is not `delivered` has empty `delivery_days` and `is_late`, and every delivered order has both filled
- **AND** `category_en` is never empty, and at least one row is `unknown`
- **AND** `vendedores.avg_review_score` is the mean over distinct (seller, order) pairs, empty for a seller whose orders have no review

### Requirement: Mock data covers every dashboard axis and filter
The mock data SHALL be varied enough that every KPI, chart and filter of the dashboard shows something meaningful.

#### Scenario: Coverage for filters and charts
- **WHEN** the generator has run
- **THEN** `pedidos` spans the years 2016, 2017 and 2018 and at least 10 customer states
- **AND** some `customer_unique_id` have 2 or more orders (repeat customers)
- **AND** some delivered orders are late (`is_late` = 1) and most are not
- **AND** `order_status` includes at least `delivered` and `canceled`
- **AND** `catalogo_productos` has at least 10 categories and some orders with several items

### Requirement: Mock data is clearly marked and stays local
Mock data SHALL be recognisable as mock and SHALL never be committed.

#### Scenario: Ids carry a mock prefix
- **WHEN** the generator has run
- **THEN** every `order_id`, `customer_unique_id` and `seller_id` starts with `mock-`

#### Scenario: Files are git-ignored
- **WHEN** the generator has written the files to `output/`
- **THEN** `git status` shows no new CSV file (they match `output/*.csv` in `.gitignore`)

#### Scenario: Regeneration is reproducible
- **WHEN** the generator runs twice
- **THEN** it produces identical files (fixed random seed)
