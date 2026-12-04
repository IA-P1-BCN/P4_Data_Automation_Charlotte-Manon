## Context

T29 fills the "Orders and revenue over time" section (placeholder since T24). The issue asks for a Plotly line chart by month that reacts to the state filter. Real Olist figures (raw Kaggle data, revenue = sum of payments):

| | Jan–Aug 2017 | Jan–Aug 2018 | Change |
|---|---|---|---|
| Revenue | R$ 3.67M | R$ 8.69M | +137 % |
| Orders | 22,968 | 53,991 | +135 % |
| Average ticket | R$ 160 | R$ 161 | +1 % |

- **Busiest month:** November 2017, with 7,544 orders and R$ 1.19M. Black Friday (24 Nov 2017) had 1,176 orders, three times the next busiest day.
- **Plateau:** 2018 stays between 6,200 and 7,300 orders a month.
- **Partial edges:** September–December 2016 have 4, 324, 0 and 1 orders. September–October 2018 have 16 and 4, all cancelled: the dataset ends there.

## Decisions

**Story: growth driven by volume.** This is the data-storytelling skill's trend story (where we started → what changed → key insight). Revenue more than doubled on the same months, and the climax is that orders explain all of it while the ticket is flat. Two alternatives were set aside: orders and ticket in two panels (shows the "why", but drops revenue and makes the reader read two panels), and orders and revenue plotted plainly (same shape twice, a data dump with no "so what"). Chosen by Manon on 2026-12-01.

**Year-over-year on the same months, not first vs last month.** Comparing one month with another is noisy (one Black Friday changes everything). Summing the months the latest year has, against the same months of the year before, is the standard business comparison, and it stays fair while the latest year is incomplete. When the year before lacks some of those months, the comparison would be unfair, so the title falls back to the busiest month. That fallback is always true and always computable.

**Subtitle wording follows the data.** "Driven by more orders, not bigger baskets" is claimed only when the ticket moved by 5 % or less. Otherwise both figures are stated without a causal claim. The headline never says more than the numbers support.

**Hide near-empty edge months, and say so.** Plotted as-is, the line would start with near-zero months in 2016 and fall to almost zero in September–October 2018, which reads as a collapse but is only the end of the extraction. Leading and trailing months with fewer than 5 % of the busiest month's orders are hidden. On the real data that keeps January 2017 (800 orders, 10.6 % of the peak) and hides October 2016 (324, 4.3 %). The caption names the hidden ranges, so nothing disappears silently, and the KPIs still count those orders. Empty months inside the period are shown as 0: hiding them would distort the line.

**Form: one line, revenue.** A single series on one axis (dataviz: trend over time → line; never a dual axis for orders and revenue). Orders and ticket are in the tooltip (rule of three). The busiest month gets the only direct label, so it marks the Black Friday peak without hard-coding "Black Friday" (which would be wrong for a filtered selection whose peak is elsewhere). The line is the accent blue, the same as T27/T28. The tooltip is a unified crosshair on the month.

**Pure, tested preparation**, following T26–T28: `monthly_trend`, `trim_sparse_edges`, `growth_headline`.

## Risks

- The 5 % threshold is a heuristic. For a small state with irregular sales, a real but quiet first month could be hidden. The caption names it, so the reader is never misled.
- With a state filter, the latest year's months may differ from the year before (one state had no order in a month). The month list compares calendar months, and months with 0 orders count as present inside the period, so the comparison stays defined.
