## 1. Dashboard auto-refresh

> Tests first (RED), then the minimum code (GREEN). Tick the criteria on the issue, not here. Covers handoff #168.

- [ ] 1.1 Tests (RED): the signature changes when a CSV is rewritten and stays the same otherwise; the data date is the latest modification time
- [ ] 1.2 Fragment with `run_every="5s"` and `st.rerun()` on a changed signature (GREEN)
- [ ] 1.3 "Data as of" under the title
- [ ] 1.4 Manual check: rewrite the CSV files (for example with `dashboard/mock_data.py` on a test `output/`), see the figures and the date change without F5, filters kept
- [ ] 1.5 `ruff check` clean
