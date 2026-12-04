## Context

T12 puts the 9 Olist CSV files into MySQL, because no query (T14 to T17) can be written or tested without the data. The script of `BRIEFING.md` already did it, but with the password and `localhost` written in the code and everything running at import time, which prevents testing it. Depends on T11 (Docker, uv, compose).

## Decisions

**Same logic, cut into small functions.** `TABLES` (CSV to table), `db_url()`, `convert_dates(df)` and `main()`, with `if __name__ == "__main__"`. Importing the module loads nothing, so the 3 unit tests (`tests/test_load_olist.py`) check the mapping, the date conversion and the URL without a MySQL server. The real load is checked on the database with `COUNT(*)`.

**Connection from the environment.** `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`: the same names as `.env`, so the script works in Docker (`DB_HOST=db`) and on the host (`localhost:3307`) without code change. `sqlalchemy.engine.URL.create` builds the URL because an f-string breaks on a password with `@` or `/`; a test covers it. `os.environ[...]` fails with a `KeyError` that names the missing variable, which is clearer than an obscure connection error.

**`load_dotenv()` in `main()`, not at import.** Importing the module in a test does not read the real `.env`.

**`if_exists="replace"`.** Drop and recreate, so the script is safe to re-run and never duplicates rows. Pandas chooses the column types, which is enough here: the date conversion is what matters for the queries.

**`scripts/` mounted in the `etl` service**, like `src/` and `queries/`, so a change to the script is seen without rebuilding the image. `pythonpath` in `pyproject.toml` gets `scripts` so the tests can import it.

## Risks

- `replace` drops the tables, so an index, a key or a view added by hand later is lost on a re-run (handoff #77). The README says so: add them in a script or a `queries/` file that can be replayed.
- The date rule is by column name suffix. A future non-date column ending in `_at` would be converted by mistake. None exists in Olist.
- The CI cannot run the script on real data: the Kaggle files are git-ignored and cannot be republished (T80).
- Ruff is not configured yet for `scripts/` (`known-first-party`, handoff #78); to do after the dashboard PRs merge.
