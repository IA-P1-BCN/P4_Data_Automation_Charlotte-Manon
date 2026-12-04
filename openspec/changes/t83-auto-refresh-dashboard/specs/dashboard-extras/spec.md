## ADDED Requirements

### Requirement: Automatic refresh when the CSV files change
The dashboard SHALL check every 5 seconds the modification times of `pedidos.csv`, `vendedores.csv` and `catalogo_productos.csv`, and SHALL reload the page content when any of them differs from the last one seen, without the user reloading the browser page.

#### Scenario: A CSV file is rewritten
- **WHEN** the ETL rewrites the 3 CSV files while the dashboard is open
- **THEN** within about 10 seconds the KPIs, charts and tables show the new figures

#### Scenario: Nothing changed
- **WHEN** the files keep the same modification times
- **THEN** the page does not reload and the user keeps what they were looking at

#### Scenario: Filters are kept
- **WHEN** the dashboard refreshes with a year and a state selected
- **THEN** the same filters are still selected afterwards

### Requirement: Data date shown
The dashboard SHALL show "Data as of <date and time>", the most recent modification time of the 3 CSV files.

#### Scenario: Date follows the data
- **WHEN** the CSV files are rewritten and the dashboard refreshes
- **THEN** "Data as of" shows the new time
