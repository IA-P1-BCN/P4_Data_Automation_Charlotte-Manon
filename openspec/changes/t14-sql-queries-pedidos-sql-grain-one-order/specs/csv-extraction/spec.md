## ADDED Requirements

### Requirement: T14 SQL: queries/pedidos.sql (grain: one order)
The project SHALL deliver T14 (issue #14): SQL: queries/pedidos.sql (grain: one order).

#### Scenario: T14 acceptance criteria are met
- WHEN T14 is reviewed against its acceptance criteria
- THEN Returns 99441 rows
- AND `order_id` is unique
- AND `SUM(payment_total)` equals `SUM(payment_value)` of `order_payments`
- AND `payment_total` is 0 (not NULL) for orders without payments
- AND `review_score` is NULL for orders without reviews
- AND Columns match the contract
