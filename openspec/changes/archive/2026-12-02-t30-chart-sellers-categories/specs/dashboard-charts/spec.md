## ADDED Requirements

### Requirement: Top sellers and categories charts
The "Top sellers and categories" section SHALL replace its placeholder with two side-by-side Plotly horizontal bar charts: the top 10 sellers and the top 10 categories by revenue, the sum of item `price` of the filtered `catalogo_productos` (no freight). The best bar is on top, the first 3 are in the accent colour, the others in the context grey, and each bar shows its share of the selection's revenue.

#### Scenario: Charts follow the filters
- **WHEN** the user selects purchase years or customer states
- **THEN** both charts, their headlines and their tables are recomputed on the filtered items only

#### Scenario: Hover gives the figures
- **WHEN** the user hovers a bar
- **THEN** the tooltip shows the full name or id, its revenue (`R$ 2,421`), its share (`4.6 %`) and the items sold

#### Scenario: Readable labels
- **WHEN** the charts are drawn
- **THEN** seller ids are shortened to 8 characters on the axis (full id in the tooltip), items without a category are grouped as `unknown`, and category names show spaces instead of underscores

#### Scenario: Fewer than 10 groups
- **WHEN** the selection has fewer than 10 sellers or categories
- **THEN** only those are shown

#### Scenario: No item in the selection
- **WHEN** the filters leave no item in `catalogo_productos`
- **THEN** the seller KPIs are still shown, and an info message replaces the charts

### Requirement: Concentration headline
Each chart title SHALL state how much of the selection's revenue its bars bring ("The top 10 sellers bring 17.8 % of revenue"), with a subtitle giving the best one's share ("The best one alone: 4.6 %"). With a single seller or category, the title reads "The only seller in this selection brings all the revenue", with no subtitle.

#### Scenario: Share is against the whole selection
- **WHEN** a selection has more than 10 sellers
- **THEN** the shares are computed on the revenue of all of them, not of the top 10 only

### Requirement: Seller KPIs from vendedores
Above the charts, three KPIs SHALL be computed from `vendedores.csv`: active sellers (number of rows), average revenue per seller, and the share of total seller revenue brought by the 10 best sellers. They are never filtered, and a caption says so.

#### Scenario: Filters do not change the seller KPIs
- **WHEN** the user changes the year or state filter
- **THEN** the three seller KPIs keep the same values

### Requirement: Ranking table views
Below each chart, a collapsed "See the figures" expander SHALL show the bars' revenue, share and items sold, in the order of the bars and the formats of the tooltip.

#### Scenario: Table matches the chart
- **WHEN** the user opens "See the figures"
- **THEN** it lists the same sellers or categories as the bars, in the same order

### Requirement: Tested ranking preparation
The rankings, headlines and seller KPIs SHALL be pure functions in `dashboard/charts.py` and `dashboard/kpis.py`, covered by `tests/test_charts.py` and `tests/test_kpis.py`: ordering, shares against the whole selection, the top-N cut, the `unknown` category, the headlines and the KPI values.

#### Scenario: Tests pass
- **WHEN** the tests are run as described in `dashboard/README.md`
- **THEN** the ranking and seller KPI tests pass
