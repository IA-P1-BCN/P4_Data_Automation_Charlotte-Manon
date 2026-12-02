## Context

`pedidos.csv` has `is_late`, `delivery_days`, `review_score` and `customer_state`, but no "days late" column. The CSV contract does not change. `is_late` and `delivery_days` are filled only for delivered orders; `review_score` can be empty.

The local mock data cannot show the conflict yet (checked on the 591 mock orders): late orders average 4.3 and on-time ones 4.2, because `mock_data.py` draws reviews without looking at lateness. And only one state (SP, 228) has 100 delivered orders; the next ones have 68 and 67.

## Decisions

**Population.** The three views use delivered orders (`is_late` filled). Score averages also leave out orders without a review, and the page says how many.

**Where the code lives.** A new module `dashboard/delivery.py` (pure data preparation and figures, no Streamlit, like `kpis.py` and `tables.py`), so `charts.py` does not grow further. `app.py` only lays the tab out.

**Tabs.** The headline, the filters and the key figures stay above the tabs, so they apply to both. "Overview" holds the current sections (customers, state revenue and map, time, sellers and categories, summary table); "Delivery and satisfaction" holds the 3 views.

**View 1, two small bar charts side by side, same 0 to 5 axis:** average review score on time vs late, and by delivery-time band. Bands (days of `delivery_days`): up to 7, 8 to 14, 15 to 21, 22 or more. Edges are a constant, read from the real distribution later. The title states the gap computed from the data ("Late orders score 1.9 points lower: 2.4 vs 4.3"), and says so plainly if the gap is zero or reversed.

**View 2, horizontal bars:** late rate by state, worst first, top 10 (`TOP_N`), the overall late rate as a reference line. States under the threshold are left out and counted in a caption.

**View 3, horizontal bars:** number of late orders in the same worst states, same order, so the two views read side by side (a high rate on few orders vs many late orders).

**Threshold: 100 delivered orders per state**, as in the issue, kept as one constant `MIN_STATE_ORDERS`. To be confirmed on the real data (not available locally yet).

**Too small to compare.** Fewer than 30 delivered orders with a review, or no order on time or none late, shows a message instead of the charts (`MIN_COMPARISON_ORDERS`).

**Colours.** From the T37 palette (`colors_for`), validated in light and dark; the late series uses the emphasis colour, on time the context grey.

**Mock data.** `mock_data.py` makes the review score depend on lateness (late orders mostly 1 to 3, as in the real EDA), and generates enough orders for several states to pass the threshold. Its coverage checks get a rule for each (a review gap exists, at least 3 states pass the threshold).

## Risks

- A bigger mock changes the figures the dashboard README quotes: re-check them.
- T38 (PR #110) also edits `app.py`; the hunks are apart, but whoever merges second may need a small rebase.
