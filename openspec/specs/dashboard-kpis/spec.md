# dashboard-kpis Specification

## Purpose
Show the data the dashboard reads (from the 3 contract CSVs, or mock files while the ETL is not ready) and its key figures, so the page is usable and its numbers match README section 6.

## Requirements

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
