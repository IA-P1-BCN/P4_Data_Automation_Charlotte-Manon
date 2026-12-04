# grain-validation Specification

## Purpose
Stop the ETL before any CSV is written when a dataset breaks its grain (a duplicated key, or revenue that no longer matches the payments), so that a join mistake never repeats silently at every run.

## Requirements

### Requirement: The ETL validates the grain of the datasets on every run
`validate_grain(datasets, engine)` in `src/olist_ETL.py` SHALL check, after extraction, that no dataset is empty, that each dataset has exactly the columns of the CSV contract (`CONTRACT_COLUMNS`) in order, that `order_id` is unique in `pedidos`, `seller_id` is unique in `vendedores`, (`order_id`, `order_item_id`) is unique in `catalogo_productos`, that fewer than 1% of orders have an empty `payment_total`, that `SUM(payment_total)` in `pedidos` equals `SUM(payment_value)` in `order_payments`, and that `SUM(price)` in `catalogo_productos` and `SUM(revenue)` in `vendedores` both equal `SUM(price)` in `order_items`. Sums SHALL be compared in whole cents, without tolerance. On failure it SHALL raise `GrainValidationError`; the caller (`main.py`, T20) calls it before writing any CSV, so nothing is written.

#### Scenario: Valid datasets
- **WHEN** every key is unique, the columns match the contract and the sums match their source tables
- **THEN** `validate_grain` returns without error

#### Scenario: Duplicated key
- **WHEN** a key is repeated in `pedidos`, `vendedores` or `catalogo_productos`
- **THEN** `GrainValidationError` names the dataset, the key and the number of duplicate rows

#### Scenario: Revenue differs from payments
- **WHEN** a sum (payments or item prices) differs from the sum of its source table by at least one cent
- **THEN** `GrainValidationError` gives both totals and the difference

#### Scenario: Float rounding noise
- **WHEN** thousands of small amounts add up to the source total except for float rounding
- **THEN** `validate_grain` returns without error

#### Scenario: Empty dataset
- **WHEN** a query returns no row
- **THEN** `GrainValidationError` says which dataset has no rows

#### Scenario: Renamed column
- **WHEN** a dataset has a column name or order that differs from the contract
- **THEN** `GrainValidationError` names the dataset and the expected columns

#### Scenario: Deliberately duplicated join
- **WHEN** `pedidos` is built by joining orders to payments without aggregating first
- **THEN** `validate_grain` raises `GrainValidationError`

#### Scenario: Too many orders without payment
- **WHEN** more than 1% of the orders have an empty `payment_total`
- **THEN** `GrainValidationError` gives the count and share and asks whether `order_payments` was loaded
