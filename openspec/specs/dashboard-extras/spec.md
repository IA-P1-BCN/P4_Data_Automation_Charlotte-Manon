# dashboard-extras Specification

## Purpose
Optional dashboard features that go beyond the required KPIs, charts and filters, such as a summary table and a map.

## Requirements

### Requirement: Sortable summary table by state
A "Summary by state" section SHALL show a table with one row per customer state of the filtered orders, highest revenue first, with orders, revenue, average ticket, late deliveries, average delivery time and average review score. Columns hold numbers, so clicking a header sorts them numerically.

#### Scenario: Figures follow the KPI rules
- **WHEN** no filter is selected
- **THEN** the revenue and orders columns add up to the "Total revenue" and "Orders" KPIs

#### Scenario: Missing values
- **WHEN** a state has no delivered or reviewed order
- **THEN** its delivery time or review cell is empty, not zero

#### Scenario: Filters apply
- **WHEN** the user selects years or states
- **THEN** the table lists only the selected states, computed on the selected years

### Requirement: CSV downloads follow the filters
Under the table, two buttons SHALL download a CSV (UTF-8, no index column): the table as shown, and the filtered orders row by row.

#### Scenario: Download matches the selection
- **WHEN** the user selects states and clicks a download button
- **THEN** the file contains only the selected years and states, and its revenue adds up to the KPI on screen

### Requirement: Tested summary table
The summary and the CSV export SHALL be pure functions in `dashboard/tables.py`, covered by `tests/test_tables.py` (rows, order, missing values, totals, CSV round trip).

#### Scenario: Tests pass
- **WHEN** the tests are run as described in `dashboard/README.md`
- **THEN** the summary table tests pass
