## ADDED Requirements

### Requirement: The map is a filter
Clicking a state on the map SHALL toggle that state in the customer-state selection of the sidebar filter. The map and the sidebar SHALL always show the same selection.

#### Scenario: Click a state
- **WHEN** the user clicks São Paulo on the map
- **THEN** the sidebar selection contains SP and every KPI and chart follows

#### Scenario: Click a second state, then the first again
- **WHEN** the user clicks RJ, then SP again
- **THEN** the selection is RJ only

### Requirement: The selection can be cleared
A visible control SHALL clear the state selection in one click. An empty selection means all states.

#### Scenario: Clear
- **WHEN** the user clicks Clear with RJ and SP selected
- **THEN** the sidebar selection is empty and the whole country is shown again

### Requirement: States without data are not selectable
A state with no orders under the current year filter SHALL stay grey, and a click on it SHALL do nothing.

#### Scenario: Click a state without data
- **WHEN** the year filter is 2016 and the user clicks a grey state
- **THEN** the selection is unchanged

### Requirement: The sidebar stays a full alternative
Selecting states in the sidebar SHALL still work and SHALL update the map, so the dashboard is usable without clicking on the map.

#### Scenario: Select in the sidebar
- **WHEN** the user picks RJ in the sidebar
- **THEN** RJ is highlighted on the map and the other states are faded

### Requirement: Seller KPIs are unchanged
The 3 seller KPIs SHALL keep ignoring the filters, and the page SHALL say so near them.

#### Scenario: Filter by a state
- **WHEN** the user selects a state
- **THEN** the seller KPIs keep their values and the caption next to them says they ignore the filters
