## Why

Grain and naming bugs usually show up here. Keep a full day.

## What Changes

Charlotte runs `docker compose run etl`; Manon opens the dashboard on the real CSVs. Compare dashboard figures with MySQL (e.g. `SELECT SUM(payment_value) FROM order_payments`). Fix column-name or grain mismatches.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `documentation`: adds the requirement of T34 (US #7)

## Impact

- Issue: #34 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #7
- Depends on: #20, #30, #26, #7
- Assignee: @Charlottedoulcet, @ManonChab
