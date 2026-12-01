## ADDED Requirements

### Requirement: Dashboard page structure
`dashboard/app.py` SHALL open with `streamlit run dashboard/app.py` (and through `docker compose up dashboard`) and lay out the page in the order the assignment asks for: title, KPI row, then one section per analysis axis (customers, geography, time, sellers and categories). Sections not implemented yet show a short placeholder naming their task.

#### Scenario: Page opens on the contract CSVs
- **WHEN** the 3 contract CSVs exist in `output/`
- **THEN** the page renders without error, with the title, the KPI section and the 4 axis sections in that order

### Requirement: Cached loading of each CSV with contract types
The dashboard SHALL load each CSV through its own loader decorated with `@st.cache_data`, applying the contract types (README section 5): `purchase_date` as a date, nullable integers (`delivery_days`, `is_late`) as nullable integers, ids and states as strings.

#### Scenario: Files are read once
- **WHEN** the user interacts with the page without the files changing
- **THEN** the CSVs are served from the cache, not read again

#### Scenario: New data is picked up
- **WHEN** a CSV in `output/` is rewritten (ETL run or mock regeneration) and the page is reloaded
- **THEN** the dashboard shows the new data without restarting Streamlit (the cache key includes the file's modification time)

### Requirement: Friendly message when data is missing
If one or more contract CSVs are missing from `output/`, the dashboard SHALL show which files are missing and how to generate them, and SHALL NOT show a Python error.

#### Scenario: Empty output folder
- **WHEN** `output/` has no CSV
- **THEN** the page lists the 3 missing files and gives the ETL command and the mock-data command, and stops there

### Requirement: Mock data banner
When the loaded data is mock data (ids starting with `mock-`, see T23), the dashboard SHALL show a visible warning that the figures are invented.

#### Scenario: Mock files loaded
- **WHEN** `pedidos.csv` contains `mock-` order ids
- **THEN** a warning banner says the data is mock data and disappears once the real CSVs replace them
