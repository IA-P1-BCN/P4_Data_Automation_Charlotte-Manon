## ADDED Requirements

### Requirement: pedidos.sql returns one row per order
`queries/pedidos.sql` SHALL return exactly one row per order (grain: `order_id`), with no filter on `order_status`, so that all 99,441 orders are kept and revenue can be checked against `order_payments`. Payments and reviews SHALL be aggregated per order in subqueries BEFORE they are joined, so an order is never repeated.

#### Scenario: One row per order
- **WHEN** `pedidos.sql` runs on the loaded Olist tables
- **THEN** it returns 99441 rows and `order_id` is unique

### Requirement: pedidos.sql columns follow the CSV contract
The result SHALL have, in this order, the columns of README section 5.1: `order_id`, `customer_unique_id`, `customer_state`, `purchase_date`, `purchase_year`, `purchase_month`, `order_status`, `payment_total`, `delivery_days`, `is_late`, `review_score`. `customer_unique_id` SHALL come from `customers` (not `customer_id`).

#### Scenario: Column names and order
- **WHEN** `pedidos.sql` runs
- **THEN** the columns are exactly the 11 above, in that order

### Requirement: payment_total is the sum of payments and never NULL
`payment_total` SHALL be the sum of `payment_value` of the order, and 0 (never NULL) when the order has no payment row.

#### Scenario: Revenue check
- **WHEN** `payment_total` is summed over all rows
- **THEN** the result equals `SUM(payment_value)` of `order_payments`

#### Scenario: Order without payment
- **WHEN** an order has no row in `order_payments`
- **THEN** its `payment_total` is 0, not NULL

### Requirement: review_score is NULL without review
`review_score` SHALL be the average score of the order's reviews, and NULL when the order has no review (no score is invented).

#### Scenario: Order without review
- **WHEN** an order has no row in `order_reviews`
- **THEN** its `review_score` is NULL

### Requirement: delivery fields are NULL when not delivered
`delivery_days` SHALL be the number of days from purchase to customer delivery, and `is_late` SHALL be 1 if the delivery is after the estimated date and 0 otherwise. Both SHALL be NULL when the order has no delivery date.

#### Scenario: Order not delivered
- **WHEN** an order has no `order_delivered_customer_date`
- **THEN** its `delivery_days` and `is_late` are NULL
