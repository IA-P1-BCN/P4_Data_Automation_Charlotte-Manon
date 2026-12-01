## Why

Feeds all 4 required KPIs and the time, geography and customers charts.

## What Changes

One row per order: `customer_unique_id`, customer state, purchase date/year/month, status, `payment_total` (payments aggregated per order in a subquery; **0** if the order has no payment row, never NULL), `delivery_days`, `is_late` (NULL if not delivered), `review_score` (one average per order, aggregated before joining; stays NULL if the order has no review, we do not invent a score). Do NOT filter by status, so the revenue check against payments holds. Respect the grain from the contract: aggregate items, payments and reviews BEFORE joining so rows are never duplicated.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `csv-extraction`: adds the requirement of T14 (US #1)

## Impact

- Issue: #14 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #1
- Depends on: #9, #12, #1
- Assignee: @Charlottedoulcet
