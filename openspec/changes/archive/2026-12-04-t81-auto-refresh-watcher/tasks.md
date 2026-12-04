## 1. Watcher script (pipeline)

> Tests first (RED), then the minimum code (GREEN). Tick the criteria on the issue, not here.

- [x] 1.1 Tests (RED) with a temporary folder and the load/ETL calls replaced by fakes: files change -> one load then one ETL; same signature -> no rerun; missing file -> nothing; load fails -> no ETL and no retry; ETL fails -> no retry
- [x] 1.2 `scripts/watch_inputs.py` with polling, 3 s stability, `INPUT_DIR` (default `kaggle`), load called as `load_olist.main(INPUT_DIR)` (GREEN)
- [x] 1.3 `ruff check` clean
