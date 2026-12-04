## Decisions

- **Copy the `etl` service**: same image (`p4-olist`), `env_file: .env`, `DB_HOST=db` and `DB_PORT=3306` forced inside Docker, `depends_on` the `db` healthcheck, same bind mounts. Only the `command` changes (`python -m scripts.watch_inputs`).
- **Profile `tools`** like `etl`: `docker compose up` for the daily work does not start it; it is started on purpose.
- **Input folder**: one host variable `INPUT_DIR` (default `./kaggle`) is the folder to watch. It is mounted read-only at `/app/input`, and inside the container `INPUT_DIR` is forced to `/app/input`, so the mount and the variable can never disagree. For the demo, point `INPUT_DIR` to a folder of 9 CSV files (the mock of issue #176 once it exists; documented in the README).
- **Logs**: `PYTHONUNBUFFERED=1`, otherwise Python buffers its output in a container and `docker compose logs watcher` shows nothing until the buffer fills.
- **Restart**: no restart policy; if it stops, the team restarts it.
