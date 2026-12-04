## Why

Today the pipeline only runs when someone types the commands. We want a demo where new rows land in the 9 input CSV files and the dashboard updates by itself. This change is the first link: notice the change and rerun the pipeline.

## What Changes

- New `scripts/watch_inputs.py`: polls the 9 input CSV files and, once they stop changing, runs `load_olist` then `main.py`.
- No new dependency (standard library polling).

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `csv-extraction`: adds the requirement that the pipeline reruns when the input CSV files change

## Impact

- Pipeline task, owner: @Charlottedoulcet (#173)
- Reuses `TABLES` and `main()` of `scripts/load_olist.py` (`load_table` already replaces each table, so a rerun never duplicates rows) and `main.py`
- `load_olist.py` has no `--kaggle-dir` command-line option (noted in closed issue #159): the watcher calls `load_olist.main(INPUT_DIR)` in Python, so no change to `load_olist.py` is needed
- Demo folder: a mock of the 9 CSV files, to be provided by issue #176 (the earlier mock of closed issue #159 was removed). This change does not depend on them existing, tests use a temporary folder
- Out of scope: the Docker service (change `t82-auto-refresh-docker-service`), the dashboard refresh (change `t83-auto-refresh-dashboard`), the mock dataset itself
