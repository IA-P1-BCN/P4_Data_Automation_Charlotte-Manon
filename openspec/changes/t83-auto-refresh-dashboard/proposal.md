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

- Dashboard task, owner: @ManonChab (#158). Covers #168
- The original request in #158 was a manual "update data" button in the UI; this change adds the automatic refresh and decides nothing about that button, which stays an open idea
- `load_csv` is already cached with the file modification time in the cache key, so a rerun re-reads a rewritten file
- Out of scope: the watcher and the Docker service (changes `t81-auto-refresh-watcher`, `t82-auto-refresh-docker-service`), the mock dataset
