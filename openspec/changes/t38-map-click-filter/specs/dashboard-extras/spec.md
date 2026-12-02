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

### Requirement: States without data are not selectable
A state with no orders under the current year filter SHALL stay grey, and a click on it SHALL do nothing.

### Requirement: The sidebar stays a full alternative
Selecting states in the sidebar SHALL still work and SHALL update the map, so the dashboard is usable without clicking on the map.

### Requirement: Seller KPIs are unchanged
The 3 seller KPIs SHALL keep ignoring the filters, and the page SHALL say so near them.
