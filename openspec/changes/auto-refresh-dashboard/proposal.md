## Why

After the ETL rewrites `output/*.csv`, the dashboard shows the new figures only after a manual reload, and nothing tells the user how fresh the numbers are. This is the last link of the "new data arrives, the dashboard updates" flow. It also covers handoff issue #168 (data freshness: last update date, refresh button, new-data banner).

## What Changes

- A small Streamlit fragment compares the modification times of the 3 CSV files every 5 seconds and reruns the page when they change.
- The page shows "Data as of <time>" (last update of the CSV files).

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `dashboard-extras`: adds the automatic refresh and the data date

## Impact

- Dashboard task, owner: @ManonChab (issue number to be added). Covers #168
- Related: open issue #158 "Update button" (a UI button to import new data). The automatic refresh here is an alternative to it that complements it; this change decides nothing about that button
- `load_csv` is already cached with the file modification time in the cache key, so a rerun re-reads a rewritten file
- Out of scope: the watcher and the Docker service (changes `auto-refresh-watcher`, `auto-refresh-docker-service`), the mock dataset
