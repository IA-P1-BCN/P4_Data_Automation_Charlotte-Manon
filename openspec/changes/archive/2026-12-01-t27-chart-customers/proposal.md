## Why

Covers the customers axis. The KPI row already says how many customers come back ("Repeat customers", T26). This chart answers the next question, what a repeat customer is worth: on the real Olist data, the 3.1 % of customers with 2+ orders bring 5.9 % of revenue, about R$ 315 each against R$ 162 for a one-time customer.

## What Changes

In the "Customers and purchase patterns" section, replace the placeholder with a Plotly chart built from the filtered `pedidos`, grouped by `customer_unique_id`: one-time vs repeat customers, compared on share of customers and share of revenue. The title is a headline computed from the data, so it states the insight for the current filters. A table view gives the figures behind the chart.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `dashboard-charts`: adds the requirement of T27 (US #4)

## Impact

- Issue: #27 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #4
- Depends on: #24
- Assignee: @ManonChab
- Code: new `dashboard/charts.py` (pure data preparation + figure), `dashboard/app.py` (section rendering), new `tests/test_charts.py`
