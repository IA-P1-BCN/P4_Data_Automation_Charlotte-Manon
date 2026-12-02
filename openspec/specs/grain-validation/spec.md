# grain-validation Specification

## Purpose
Stop the ETL before any CSV is written when a dataset breaks its grain (a duplicated key, or revenue that no longer matches the payments), so that a join mistake never repeats silently at every run.

## Requirements

### Requirement: The ETL validates the grain of the datasets on every run
`validate_grain(datasets, engine)` in `src/olist_ETL.py` SHALL check, after extraction, that `order_id` is unique in `pedidos`, `seller_id` is unique in `vendedores`, (`order_id`, `order_item_id`) is unique in `catalogo_productos`, and that `SUM(payment_total)` in `pedidos` equals `SUM(payment_value)` in `order_payments` (tolerance of 0.01). On failure it SHALL raise `GrainValidationError`; the caller (`main.py`, T20) calls it before writing any CSV, so nothing is written.

#### Scenario: Valid datasets
- **WHEN** every key is unique and the revenue matches the payments
- **THEN** `validate_grain` returns without error

#### Scenario: Duplicated key
- **WHEN** a key is repeated in `pedidos`, `vendedores` or `catalogo_productos`
- **THEN** `GrainValidationError` names the dataset, the key and the number of duplicate rows

#### Scenario: Revenue differs from payments
- **WHEN** `SUM(payment_total)` differs from `SUM(payment_value)` by more than 0.01
- **THEN** `GrainValidationError` gives both totals and the difference

#### Scenario: Deliberately duplicated join
- **WHEN** `pedidos` is built by joining orders to payments without aggregating first
- **THEN** `validate_grain` raises `GrainValidationError`
