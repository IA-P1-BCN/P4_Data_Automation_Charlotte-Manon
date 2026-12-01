## Why

Covers the geography axis. A business user should leave this section knowing where the revenue comes from: on the real Olist data, 3 states (SP, RJ, MG) bring 62.6 % of revenue, São Paulo alone 37.5 %. São Paulo's share grows from 35.3 % in 2017 to 39.3 % in 2018, and the year filter shows this without another chart.

## What Changes

In the "Revenue by state" section, replace the placeholder with a Plotly horizontal bar chart of revenue by customer state from the filtered `pedidos`. Bars are sorted by revenue. The top 3 states are highlighted, and the rest are in grey for context. The title is a headline computed from the data ("3 states bring 62.6 % of revenue"). A table view gives the figures behind the chart.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `dashboard-charts`: adds the requirement of T28 (US #4)

## Impact

- Issue: #28 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #4
- Depends on: #24
- Assignee: @ManonChab
- Code: `dashboard/charts.py` (state revenue, headline, figure, table, state names), `dashboard/app.py` (section rendering), `tests/test_charts.py`
