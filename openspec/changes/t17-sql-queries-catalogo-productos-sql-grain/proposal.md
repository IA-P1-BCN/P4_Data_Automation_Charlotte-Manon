## Why

Feeds the key categories chart, category KPIs (revenue per category, freight share = freight_value / price) and and year/state filters apply because those columns are present.

## What Changes

One row per (`order_id`, `order_item_id`) with English category (join `categoria_traduccion`; fallback chain: English name, else the Portuguese name, else `'unknown'`, so `category_en` is never NULL: about 610 products have no category and 2 Portuguese categories have no translation, to be confirmed in MySQL), seller, price, freight, purchase year, customer state.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `csv-extraction`: adds the requirement of T17 (US #1)

## Impact

- Issue: #17 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #1
- Depends on: #9, #12, #1
- Assignee: @Charlottedoulcet
