## ADDED Requirements

### Requirement: Choropleth map of revenue by state
Under the "Revenue by state" bar chart, a Plotly choropleth map of Brazil SHALL colour each customer state of the filtered orders by revenue, darker meaning more revenue, with a colour bar. The title names the biggest market and its share of revenue. State borders come from `dashboard/assets/brazil_states.geojson`, so the map needs no network access.

#### Scenario: Hover gives the figures
- **WHEN** the user hovers a state
- **THEN** the tooltip shows its name and code, revenue, share of revenue and orders

#### Scenario: State filter applied
- **WHEN** the user selects some states
- **THEN** only those states are coloured, the other states stay on the map in grey, and the title is recomputed on the selection

#### Scenario: Year filter applied
- **WHEN** the user selects years
- **THEN** the colours reflect the revenue of those years only

### Requirement: Tested map preparation
The map figure SHALL be a pure function in `dashboard/charts.py`, covered by `tests/test_charts.py`: the coloured states, the grey base of all states, and the headline.

#### Scenario: Tests pass
- **WHEN** the tests are run as described in `dashboard/README.md`
- **THEN** the map tests pass
