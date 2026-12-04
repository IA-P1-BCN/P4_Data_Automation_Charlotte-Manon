## Why

The watcher (change `auto-refresh-watcher`) must run on its own next to MySQL and the dashboard, started with one Docker command, and the team must know how to use it.

## What Changes

- New `watcher` service in `docker-compose.yml`, modelled on the `etl` service.
- A README section "Data freshness": how new data reaches the dashboard, how to start the watcher, how to try it with the mock folder.

## Capabilities

### New Capabilities
<!-- none: specs are grouped by user story -->

### Modified Capabilities
- `docker-environment`: adds the `watcher` service
- `documentation`: adds the data freshness section

## Impact

- Pipeline/Docker task, owner: @Charlottedoulcet (issue number to be added)
- Depends on: change `auto-refresh-watcher`
- Demo and test folder: `INPUT_DIR=tests/fixtures/olist_mock` (the 9-CSV mock of closed issue #159, generator `scripts/make_mock_olist.py`). The fixtures may live on another branch: this change does not depend on them existing
- `load_olist.py` has no `--kaggle-dir` option (noted in #159); the watcher calls `load_olist.main(INPUT_DIR)` in Python, so no CLI change is needed
- Out of scope: the watcher logic, the dashboard refresh, the mock dataset itself
