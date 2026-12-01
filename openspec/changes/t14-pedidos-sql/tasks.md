## 1. T14 — SQL: queries/pedidos.sql (grain: one order) (#14)

> Mirror of the acceptance criteria of issue #14. Tick them on the issue, not here.

- [ ] 1.1 Returns 99441 rows
- [ ] 1.2 `order_id` is unique
- [ ] 1.3 `SUM(payment_total)` equals `SUM(payment_value)` of `order_payments`
- [ ] 1.4 `payment_total` is 0 (not NULL) for orders without payments
- [ ] 1.5 `review_score` is NULL for orders without reviews
- [ ] 1.6 Columns match the contract
