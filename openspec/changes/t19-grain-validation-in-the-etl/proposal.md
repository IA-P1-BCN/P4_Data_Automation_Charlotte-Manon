## Why

A grain mistake repeats silently at every run; this is the safeguard the assignment requires.

## What Changes

After extraction, check on every run: unique key per dataset (`order_id` in `pedidos`, `seller_id` in `vendedores`, `order_id`+`order_item_id` in `catalogo_productos`) and total revenue equals `SUM(payment_value)` from `order_payments`. On failure raise a clear error and do not write CSVs.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `grain-validation`: adds the requirement of T19 (US #2)

## Impact

- Issue: #19 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #2
- Depends on: #18, #2
- Assignee: @Charlottedoulcet
