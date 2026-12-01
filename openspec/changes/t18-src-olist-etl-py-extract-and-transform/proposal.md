## Why

Core of the automation: SQL in, clean DataFrames out.

## What Changes

Read each `.sql` file, run it with pandas/SQLAlchemy, light cleaning (dates, types), return one DataFrame per dataset.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `csv-extraction`: adds the requirement of T18 (US #1)

## Impact

- Issue: #18 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #1
- Depends on: #13, #14, #1
- Assignee: @Charlottedoulcet
