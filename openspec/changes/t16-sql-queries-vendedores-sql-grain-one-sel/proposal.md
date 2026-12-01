## Why

Feeds the key sellers chart and seller KPIs (active sellers, top-10 revenue share).

## What Changes

One row per `seller_id`: state, distinct orders, items, revenue (sum of item price), average review score: **one score per distinct (seller, order)**, then the mean over those pairs. Joining reviews directly to items would count an order several times when it has several items from the same seller (same duplicate-row trap as the revenue example). Respect the grain from the contract: aggregate items, payments and reviews BEFORE joining so rows are never duplicated.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `csv-extraction`: adds the requirement of T16 (US #1)

## Impact

- Issue: #16 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #1
- Depends on: #9, #12, #1
- Assignee: @Charlottedoulcet
