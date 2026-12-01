## ADDED Requirements

### Requirement: Monthly series from the filtered orders
The chart SHALL group the filtered `pedidos` by purchase month (`purchase_year`, `purchase_month`) and compute, for each month, its orders, its revenue (sum of `payment_total` over orders of every status, the "Total revenue" KPI rule) and its average ticket (revenue / orders). Every calendar month between the first and the last month of the selection appears, and a month with no order has 0 orders and 0 revenue.

#### Scenario: Figures on the full data
- **WHEN** no filter is selected
- **THEN** the monthly revenues add up to the "Total revenue" KPI, and the monthly orders add up to the "Orders" KPI

#### Scenario: Month without orders inside the period
- **WHEN** a calendar month between the first and last month has no order
- **THEN** it appears with 0 orders and 0 revenue, and its average ticket shows `—`

#### Scenario: State filter
- **WHEN** the user selects customer states
- **THEN** the series, the headline and the busiest month are recomputed on those states' orders only

### Requirement: Near-empty edge months are hidden
The chart SHALL hide the leading and trailing months that have fewer than 5 % of the busiest month's orders, so the dataset's partial first and last months do not look like a collapse. Months inside the period are never hidden. A caption under the chart names the hidden months, as ranges ("Hidden at the edges, with fewer than 5 % of the busiest month's orders: Sep–Dec 2016, Sep–Oct 2018").

#### Scenario: Partial edges of the real data
- **WHEN** the selection starts or ends with near-empty months
- **THEN** the line starts at the first month with at least 5 % of the busiest month's orders and ends at the last such month, and the caption lists the hidden ranges

#### Scenario: Nothing to hide
- **WHEN** no edge month is below the threshold
- **THEN** every month is shown and no caption is displayed

### Requirement: Monthly revenue line chart
The "Orders and revenue over time" section SHALL replace its placeholder with a Plotly line chart: x axis "Purchase month", y axis "Revenue (R$)", one line of monthly revenue in the accent colour. The busiest month by revenue is marked with a dot and labelled with its month and revenue ("Nov 2017: R$ 1.19M").

#### Scenario: Hover gives the rule of three
- **WHEN** the user hovers a month
- **THEN** the tooltip shows the month, its revenue (`R$ 1,194,883`), orders (`7,544`) and average ticket (`R$ 158`)

### Requirement: Growth headline
The chart title SHALL state the year-over-year revenue growth of the latest year shown against the same months of the year before ("Revenue up 137 % on the same months of 2017", or "down" when it falls), with a subtitle saying what drives it.

#### Scenario: Growth driven by the number of orders
- **WHEN** the average ticket changed by 5 % or less
- **THEN** the subtitle reads "Driven by more orders (+135 %), not bigger baskets (+1 %)", or "Driven by fewer orders (-20 %), not smaller baskets (-2 %)" when orders fell

#### Scenario: Ticket moved too
- **WHEN** the average ticket changed by more than 5 %
- **THEN** the subtitle states both figures without a causal claim: "Orders +40 %, average ticket +12 %"

#### Scenario: Headline follows the filters
- **WHEN** the state filter changes
- **THEN** the growth figures are recomputed on the selected states and match the tooltip figures

#### Scenario: No previous year to compare with
- **WHEN** the year before the latest year shown does not have all the same months (for example, only 2018 is selected)
- **THEN** the title reads "Busiest month: March 2018, R$ 1.16M", with no subtitle

### Requirement: Monthly table view
Below the chart, a collapsed "See the figures" expander SHALL show, for each month shown in the chart, its orders, revenue and average ticket, in the formats of the tooltip.

#### Scenario: Table matches the chart
- **WHEN** the user opens "See the figures"
- **THEN** it lists the same months as the line, in chronological order

### Requirement: Tested monthly preparation
The monthly series, edge trimming and headline SHALL be pure functions in `dashboard/charts.py`, covered by `tests/test_charts.py`. The tests cover the figures, a month with no order, the trimming of both edges, the growth headline with each subtitle wording, and the fallback title.

#### Scenario: Tests pass
- **WHEN** `uv run pytest` is run as described in `dashboard/README.md`
- **THEN** the monthly trend tests pass
