## 1. Docker service and README (pipeline)

> Tick the criteria on the issue, not here.

- [ ] 1.1 Check first (RED): `docker compose --profile tools config` has no `watcher` service
- [ ] 1.2 `watcher` service in `docker-compose.yml` as specified (GREEN: the same command shows it)
- [ ] 1.3 Manual run on a folder of 9 CSV files (the mock of issue #176, or `kaggle/`): modify an input CSV and see `output/*.csv` rewritten (log lines of `docker compose logs watcher`)
- [ ] 1.4 README section "Data freshness" (commands, mock folder, failure behaviour)
