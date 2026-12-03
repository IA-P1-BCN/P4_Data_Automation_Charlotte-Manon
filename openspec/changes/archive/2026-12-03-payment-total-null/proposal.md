## Why

Handoff #148: an order with no payment row had `payment_total` = 0, which hides a load without payments as cheap orders. The project already uses NULL for "does not apply".

## What Changes

- `pedidos.payment_total` is NULL for an order without payment row (README 5.5, 5.1, 6).
- `validate_grain` fails when more than 1% of orders have an empty `payment_total`.
- Dashboard side (Average ticket = revenue / paid orders) is #145, Manon's.

## Capabilities

### Modified Capabilities
- `csv-extraction`: payment_total NULL rule
- `grain-validation`: unpaid-share check

## Impact

Issue #148, assignee Charlottedoulcet. Merge before or with the dashboard PR (#145).
