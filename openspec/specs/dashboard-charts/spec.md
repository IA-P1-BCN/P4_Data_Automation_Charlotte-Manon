# dashboard-charts Specification

## Purpose
Give the dashboard one Plotly chart per analysis axis (customers, geography, time, sellers and categories), each computed from the filtered contract CSVs and titled with the insight it shows, so a business user can explore the data beyond the KPI row (US #4).

## Requirements

### Requirement: Customer segments from the filtered orders
The chart SHALL split the customers of the filtered `pedidos`, grouped by `customer_unique_id`, into "One-time" (exactly 1 order within the selection) and "Repeat" (2 or more orders within the selection, the "Repeat customers" KPI rule). Revenue is the sum of `payment_total` over orders of every status (the "Total revenue" KPI rule).

#### Scenario: Figures per segment
- **WHEN** the segments are computed
- **THEN** each segment has its number of customers, share of customers, revenue, share of revenue and revenue per customer, and the two shares of customers and the two shares of revenue each add up to 100 %

#### Scenario: Figures on the full data
- **WHEN** no filter is selected
- **THEN** the share of repeat customers equals the "Repeat customers" KPI, and the revenue of both segments adds up to the "Total revenue" KPI

#### Scenario: Figures follow the filters
- **WHEN** the user selects years or states
- **THEN** the segments are recomputed on the filtered orders only, so a customer with one order in 2017 and one in 2018 is a one-time customer when a single year is selected

### Requirement: One-time vs repeat chart
The "Customers and purchase patterns" section SHALL replace its placeholder with a Plotly horizontal grouped bar chart: one bar group per segment ("One-time", "Repeat") on the y axis, two bars per group (share of customers, share of revenue), on a single x axis "Share of total (%)" from 0 to 100 %.

#### Scenario: Chart is readable without colour
- **WHEN** the chart is shown
- **THEN** it has a title, an x-axis label, a legend for the two measures and a direct value label on every bar (`96.9 %`)

#### Scenario: Hover gives the absolute figure
- **WHEN** the user hovers a bar
- **THEN** the tooltip shows the segment, the measure, the share and the absolute figure (customers as `93,099`, revenue as `R$ 15,064,849`)

### Requirement: Headline title
The chart title SHALL state the insight with figures computed from the current selection, in the form "Repeat customers are 3.1 % of buyers but 5.9 % of revenue", with a subtitle "Each spends R$ 315 on average, vs R$ 162 for a one-time customer". Amounts use the T26 formats (`R$` without decimals, percentages with one decimal).

#### Scenario: Title follows the filters
- **WHEN** the filters change
- **THEN** the title and subtitle figures are recomputed and match the bars

#### Scenario: Repeat customers bring less than their share
- **WHEN** the repeat share of revenue is below the repeat share of customers
- **THEN** the title reads "Repeat customers are X % of buyers and only Y % of revenue", so it never claims a contrast the figures don't show

#### Scenario: No repeat customer in the selection
- **WHEN** no customer has 2 or more orders in the filtered orders
- **THEN** the title reads "No repeat customer in this selection", the subtitle is omitted, the repeat bars show `0.0 %`, and nothing shows `nan` or raises an error

### Requirement: Table view
Below the chart, a collapsed "See the figures" expander SHALL show the table behind it: for each segment, customers, share of customers, revenue, share of revenue and revenue per customer, in the same formats as the chart.

#### Scenario: Table matches the chart
- **WHEN** the user opens "See the figures"
- **THEN** the shares in the table are the same as the bar labels

### Requirement: Tested data preparation
The segment calculation SHALL be a pure function in `dashboard/charts.py`, with no Streamlit, covered by `tests/test_charts.py`: the figures on a small fixed DataFrame, and the case with no repeat customer.

#### Scenario: Tests pass
- **WHEN** `uv run pytest` is run as described in `dashboard/README.md`
- **THEN** the customer-segment tests pass

### Requirement: Revenue per customer state from the filtered orders
The chart SHALL group the filtered `pedidos` by `customer_state` and compute, for each state, its revenue (sum of `payment_total` over orders of every status, the "Total revenue" KPI rule), its share of the selection's revenue, its number of orders and its average ticket (revenue / orders). States are sorted by revenue, highest first.

#### Scenario: Figures on the full data
- **WHEN** no filter is selected
- **THEN** every state of `pedidos.csv` appears once, and the revenues add up to the "Total revenue" KPI

#### Scenario: Year filter
- **WHEN** the user selects one or more purchase years
- **THEN** revenues, shares and the order of the bars are recomputed on the orders of those years only

#### Scenario: State filter
- **WHEN** the user selects customer states
- **THEN** only the selected states appear, and their shares are shares of the selected states' revenue

### Requirement: Ranked state bar chart with the top 3 highlighted
The "Revenue by state" section SHALL replace its placeholder with a Plotly horizontal bar chart: one bar per state (state code on the y axis, highest revenue at the top), and an x axis "Revenue (R$)". The 3 states with the most revenue use the accent colour, and the other states use a grey context colour.

#### Scenario: Selective labels
- **WHEN** the chart is shown
- **THEN** only the 3 highlighted bars carry a direct label with their share (`37.5 %`), so the grey bars stay quiet

#### Scenario: Hover gives the detail
- **WHEN** the user hovers any bar
- **THEN** the tooltip shows the state's full name and code ("São Paulo (SP)"), its revenue (`R$ 5,998,227`), share, orders (`41,746`) and average ticket (`R$ 144`)

#### Scenario: Every state stays readable
- **WHEN** many states are shown
- **THEN** the chart height grows with the number of states, so every state code is visible without overlapping

### Requirement: Revenue concentration headline
The chart title SHALL state the concentration with figures computed from the current selection: "3 states bring 62.6 % of revenue", with the subtitle "São Paulo alone: 37.5 %" (full name of the top state, share with one decimal).

#### Scenario: Headline follows the filters
- **WHEN** the filters change
- **THEN** the title and subtitle figures, and the name of the top state, are recomputed and match the bars

#### Scenario: 3 states or fewer in the selection
- **WHEN** the selection contains 2 or 3 states
- **THEN** the title reads "São Paulo brings 60.2 % of the selected states' revenue", with no subtitle, instead of a top-3 share of 100 %

#### Scenario: A single state
- **WHEN** the selection contains a single state
- **THEN** the title reads "All revenue in this selection comes from São Paulo", with no subtitle

### Requirement: State revenue table view
Below the chart, a collapsed "See the figures" expander SHALL show, for each state in the chart order, its name, code, revenue, share, orders and average ticket, in the formats of the tooltip.

#### Scenario: Table matches the chart
- **WHEN** the user opens "See the figures"
- **THEN** the states are in the same order as the bars, and the shares match the bar labels

### Requirement: Tested state revenue preparation
The state revenue and headline calculations SHALL be pure functions in `dashboard/charts.py`, covered by `tests/test_charts.py`: the figures and order on a small fixed DataFrame, and the headline for more than 3 states, for 2–3 states and for a single state.

#### Scenario: Tests pass
- **WHEN** `uv run pytest` is run as described in `dashboard/README.md`
- **THEN** the state revenue tests pass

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
