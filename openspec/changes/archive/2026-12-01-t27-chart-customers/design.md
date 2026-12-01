## Context

T27 fills the "Customers and purchase patterns" section (placeholder since T24). The T26 KPI row already shows unique customers and the share of repeat customers, so the chart must add something the KPIs don't. Real Olist figures (all 99,441 orders, raw Kaggle data):

| Segment | Customers | Share of customers | Share of revenue | Revenue per customer |
|---|---|---|---|---|
| One-time | 93,099 | 96.9 % | 94.1 % | R$ 162 |
| Repeat (2+) | 2,997 | 3.1 % | 5.9 % | R$ 315 |

Customers with 3+ orders are 0.26 % of the total, and the maximum is 17 orders.

## Decisions

**Story: "repeat customers are worth about 2×", not "how often customers come back".** A distribution of customers by order count (1, 2, 3, 4+) would be one huge bar plus slivers, and would mostly repeat the "Repeat customers" KPI. The new information is the contrast between the share of customers and the share of revenue (data-storytelling skill: lead with the "so what", contrast and compare, don't data dump). Chosen by Manon on 2026-12-01.

**Form: horizontal grouped bars, two measures on one % axis.** Both measures are shares of a total, so they share one 0–100 % axis, with no dual axis (dataviz skill: one axis). Bars are horizontal so the segment names read naturally. This is 2 series, so colour alone is enough, but each bar still gets a direct label and the chart has a legend.

**Headline title computed from the data.** The title states the insight ("Repeat customers are 3.1 % of buyers but 5.9 % of revenue") for the current filters, and the subtitle gives revenue per customer. A fixed title such as "Customer behaviour" would make the reader look for the point themselves.

**Colours: dataviz reference categorical slots 1 and 2.** Share of customers = blue, share of revenue = orange: light `#257de0` / `#f47230`, dark `#338ced` / `#e76624`. Validated with `validate_palette.js`: every check passes in both modes, except a light-mode contrast WARN on orange (2.88:1). That warning requires visible labels or a table view, and the chart has both. The colours are set explicitly on the traces so Streamlit's theme does not repaint them, and the light or dark pair is picked from the active Streamlit theme.

**Repeat = 2+ orders within the selection.** This matches the T26 KPI, so the chart and the KPI never disagree. As a consequence, filtering to one year can turn a repeat customer into a one-time customer, and the spec states this.

**Pure data preparation, tested.** `customer_segments(pedidos)` in `dashboard/charts.py` returns the per-segment figures, and the figure builder takes that output. Streamlit only renders. This follows the T26 `kpis.py` pattern and handoff point #60 (KPIs had no committed tests).

## Risks

- With very narrow filters (one small state and one year), there may be no repeat customer at all. The spec defines that case: a dedicated title, and `0.0 %` bars.
- The ~2× figure comes from repeat customers placing more orders (their average ticket is slightly lower, R$ 149 vs R$ 162). The subtitle says "spends … on average" per customer, which is accurate. It doesn't claim each order is bigger.
