## Why

Covers the time axis. A business user should leave this section knowing whether Olist is growing, how fast, and why. On the real data, revenue for January–August 2018 is up 137 % on January–August 2017, and orders are up 135 % while the average ticket is flat (+1 %): growth comes from more orders, not bigger baskets. The busiest month is November 2017 (Black Friday).

## What Changes

In the "Orders and revenue over time" section, replace the placeholder with a Plotly line chart of monthly revenue from the filtered `pedidos`:
- the busiest month is marked;
- the title is a headline computed from the data (year-over-year growth on the same months, and what drives it);
- the tooltip gives revenue, orders and average ticket for each month;
- near-empty months at the edges of the data are hidden, with a caption saying which ones;
- a table view gives the figures behind the chart.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `dashboard-charts`: adds the requirement of T29 (US #4)

## Impact

- Issue: #29 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #4
- Depends on: #24
- Assignee: @ManonChab
- Code: `dashboard/charts.py` (monthly series, edge trimming, headline, figure, table), `dashboard/app.py` (section rendering), `tests/test_charts.py`
