## Why

No query can be written or tested without the data in MySQL.

## What Changes

Add `scripts/load_olist.py` (based on the script in the README) that loads the 9 Kaggle CSVs (from the git-ignored `kaggle/` folder) into MySQL with the required table names, converting date columns.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `csv-extraction`: adds the requirement of T12 (US #1)

## Impact

- Issue: #12 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon) — the board status lives on the issue, not here
- User story: #1
- Depends on: #11, #1
- Assignee: @Charlottedoulcet
