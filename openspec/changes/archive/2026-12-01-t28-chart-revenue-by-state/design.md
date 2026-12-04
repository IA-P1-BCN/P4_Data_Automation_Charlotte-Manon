## Context

T28 fills the "Revenue by state" section (placeholder since T24). The issue asks for a Plotly chart sorted by revenue that reacts to the year filter. Real Olist figures (all 99,441 orders, raw Kaggle data, revenue = sum of payments):

| | Revenue share |
|---|---|
| São Paulo (SP) | 37.5 % |
| SP + RJ + MG | 62.6 % |
| Top 7 states | 80.9 % |
| 14 smallest states together | 6.3 % |

By year, São Paulo's share is 35.3 % in 2017 and 39.3 % in 2018. 2016 has only 21 states and R$ 59k, almost nothing.

## Decisions

**Story: concentration, "3 states bring 62.6 % of revenue".** This was framed with the data-storytelling skill as a problem story. Setup: customers buy from all 27 states. Conflict: three South-East states bring almost two thirds of revenue, and São Paulo's weight grows. Resolution: the other 24 states share the remaining 37 %. The alternative story was "customers far from São Paulo spend up to 84 % more per order" (R$ 200–264 vs R$ 144). It was set aside because the ticket includes freight, which is higher far from SP, so the gap is partly shipping and the chart could not honestly say "they buy more". It also left the issue's "sorted by revenue", and it fits the T33 map better. Chosen by Manon on 2026-12-01.

**Headline, not label.** "3 states bring 62.6 % of revenue" follows the skill's formula (specific number + business impact), not "Revenue by customer state". The subtitle names the top state in full, since state codes are jargon for part of the audience. The wording changes when the selection has 3 states or fewer, so the title never claims a "top 3 = 100 %".

**Form: ranked horizontal bars, emphasis colouring.** This uses the dataviz "emphasis" form: one accent hue for the point (the top 3) and grey for the context. It is not a categorical palette, because the states aren't separate series to tell apart. Bars are horizontal so 27 state codes read without rotation. The height grows with the number of states. Only the 3 highlighted bars carry a share label (selective direct labels), and every bar has a tooltip.

**Colours.** Accent = dataviz categorical slot 1 blue (light `#257de0`, dark `#338ced`), the same blue as "share of customers" in T27. Context grey: light `#8c8c8c` (3.36:1 on white), dark `#6b6b6b` (3.30:1 on `#191919`), checked with `contrast()` from `validate_palette.js`. Both clear 3:1, so the grey bars stay visible. The emphasis doesn't rely on colour alone: the 3 highlighted bars are the only labelled ones, they sit at the top, and the title names them.

**Rule of three in the tooltip.** The bar shows revenue. The tooltip adds share, orders and average ticket. The ticket gap of distant states stays available to a curious reader, without a second panel (no data dump).

**State names.** A fixed mapping of the 27 Brazilian state codes (UF) to their names lives in `charts.py`. T33 (map) can reuse it.

**Pure, tested preparation.** `revenue_by_state(pedidos)` and `state_revenue_headline(states)` are pure functions, following T26/T27.

## Risks

- The chart only shows states with at least one order in the selection. That's correct, but with narrow filters the "top 3" may be just 3 small states. The title still reads true, because it is computed.
- 2016 is almost empty (R$ 59k of revenue, 21 states). The headline stays correct but will rest on few orders. That's acceptable, and the caption shows the order count.
