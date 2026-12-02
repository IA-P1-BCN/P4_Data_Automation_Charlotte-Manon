## ADDED Requirements

### Requirement: Sellers query returns one row per seller
`queries/vendedores.sql` SHALL return exactly one row per `seller_id`, with the
columns `seller_id`, `seller_state`, `n_orders`, `n_items`, `revenue` and
`avg_review_score`, in this order (README section 5.2).

#### Scenario: One row per seller
- WHEN the query runs on the loaded Olist data
- THEN `seller_id` is unique
- AND there are at most 3095 rows
- AND the columns match the contract

### Requirement: Seller revenue is the sum of item prices
`revenue` SHALL be the sum of `order_items.price` per seller, with no freight and
no vouchers, and this definition SHALL be documented in the SQL file.

#### Scenario: Revenue matches the items
- WHEN `revenue` is summed over all sellers
- THEN it equals `SUM(price)` of `order_items`
- AND `n_items` summed over all sellers equals the number of rows of `order_items`

### Requirement: Seller review score counts each order once
`avg_review_score` SHALL be the mean, over the distinct (seller, order) pairs of
a seller, of one score per order. It SHALL be NULL when the seller has no review.
Items and reviews SHALL be aggregated before joining so no order is counted twice.

#### Scenario: Several items from one seller in one order
- GIVEN an order with several items from the same seller
- WHEN `avg_review_score` is computed
- THEN that order's score counts once for that seller

### Requirement: Sellers CSV ignores the dashboard filters
`vendedores` has no year or customer state column, so the dashboard filters
SHALL NOT apply to it (README section 5.4).

#### Scenario: Filter note
- WHEN the contract is read
- THEN it states that `vendedores` only feeds the seller KPIs, which ignore the filters
