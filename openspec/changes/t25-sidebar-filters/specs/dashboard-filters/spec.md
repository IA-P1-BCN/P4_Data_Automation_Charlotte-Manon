## ADDED Requirements

### Requirement: T25 Sidebar filters: year and state
The project SHALL deliver T25 (issue #25): Sidebar filters: year and state.

#### Scenario: T25 acceptance criteria are met
- WHEN T25 is reviewed against its acceptance criteria
- THEN Both filters work
- AND Filters apply to `pedidos` and `catalogo_productos` (they have `purchase_year` and `customer_state`)
- AND `vendedores` has no year/state column: its seller KPIs ignore the filters, and the dashboard README says so
