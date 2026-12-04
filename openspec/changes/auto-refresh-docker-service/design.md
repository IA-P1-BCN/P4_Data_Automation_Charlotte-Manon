## Decisions

- **Copy the `etl` service**: same image (`p4-olist`), `env_file: .env`, `DB_HOST=db` and `DB_PORT=3306` forced inside Docker, `depends_on` the `db` healthcheck, same bind mounts. Only the `command` changes (`python -m scripts.watch_inputs`).
- **Profile `tools`** like `etl`: `docker compose up` for the daily work does not start it; it is started on purpose.
- **Input folder**: `INPUT_DIR` is an environment variable with a default, and the folder is mounted read-only. The default is the Kaggle folder; for the demo, point both the mount and `INPUT_DIR` to `tests/fixtures/olist_mock` (documented in the README).
- **Restart**: no restart policy; if it stops, the team restarts it.
