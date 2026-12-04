## ADDED Requirements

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
