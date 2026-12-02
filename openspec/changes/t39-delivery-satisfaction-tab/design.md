## Context

`pedidos.csv` has `is_late`, `delivery_days`, `review_score` and `customer_state`, but no "days late" column. The CSV contract does not change.

## Decisions

**Delivery-time bands, not days late.** View 1 compares on time vs late and bands of `delivery_days`; the band edges are set from the real distribution during the plan.

**100 delivered orders per state** is a first guess, so that a handful of orders cannot top the late-rate chart. Confirm it on the real data.

**Theme first.** Colours come from the T37 palette, so T39 starts after T37.
