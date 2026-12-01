# dashboard-filters Specification

## Purpose
Let the user narrow the dashboard to purchase years and customer states, applied once before every KPI and chart; seller KPIs are not filtered.

## Requirements

### Requirement: Year and state filters in the sidebar
The dashboard SHALL offer two multi-select filters in `st.sidebar`: purchase year and customer state. Their options come from `pedidos` (the years and states present in the data, sorted). An empty selection means "all", so the page shows every order by default.

#### Scenario: Default view
- **WHEN** the page opens and no filter is selected
- **THEN** every order of `pedidos` and every row of `catalogo_productos` is used

#### Scenario: Filtering by year
- **WHEN** the user selects one or more years
- **THEN** only orders and sold items purchased in those years are used

#### Scenario: Filtering by state
- **WHEN** the user selects one or more customer states
- **THEN** only orders and sold items whose `customer_state` is one of them are used

#### Scenario: Both filters together
- **WHEN** the user selects years and states
- **THEN** only rows matching a selected year AND a selected state are used

### Requirement: Filters apply before KPIs and charts
The filters SHALL be applied once, to `pedidos` and `catalogo_productos` (both have `purchase_year` and `customer_state`), before any KPI or chart is computed, and the page SHALL say how many orders are shown.

#### Scenario: Visible count
- **WHEN** filters are applied
- **THEN** a caption under the title states the number of orders shown

#### Scenario: No matching order
- **WHEN** the selected years and states match no order
- **THEN** the page says so and shows no KPI or chart

### Requirement: Seller KPIs are not filtered
`vendedores` has no year or customer-state column (README section 5.4), so the filters SHALL NOT apply to it, and the sidebar and the dashboard README SHALL say so.

#### Scenario: vendedores unchanged
- **WHEN** any filter is selected
- **THEN** `vendedores` keeps all its rows
- **AND** the sidebar notes that seller KPIs cover all years and states
