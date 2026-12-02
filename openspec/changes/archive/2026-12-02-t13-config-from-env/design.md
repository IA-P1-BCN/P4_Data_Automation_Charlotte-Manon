## Context

T13 gives the project one place to read the database settings: `src/config.py`. The ETL (T18 to T20) and the queries (T14 to T17) need a connection, and nothing must be written in the code. Depends on nothing; T12 (`scripts/load_olist.py`) already reads the same variables on its own.

## Decisions

**One function, `get_db_url()`.** It returns a `sqlalchemy.engine.URL`, so the caller passes it straight to `create_engine`. The 3 unit tests (`tests/test_config.py`) check the URL, the password escaping and the error without a MySQL server.

**`URL.create`, not an f-string.** An f-string breaks on a password with `@` or `/`; `URL.create` escapes it. A test covers it. The driver is `mysql+mysqlconnector`, the one declared in `pyproject.toml`.

**`load_dotenv()` at import.** The settings are read once, when the module is imported. A test can then remove a variable with `monkeypatch` and the real `.env` does not put it back. Unlike T12, where `load_dotenv()` sits in `main()` because that script has a `main()`; `config.py` has no entry point, so import time is the only place.

**All missing variables in one error.** `ValueError("Missing environment variables: DB_HOST, DB_PASSWORD")` lists every missing name, so the user fixes `.env` in one go instead of one run per variable. An empty value (`DB_HOST=`) counts as missing.

**`pythonpath` gets `.`** in `pyproject.toml` so the tests can write `from src.config import ...`; `src/` is a package (`src/__init__.py`).

## Risks

- `scripts/load_olist.py` keeps its own `db_url()`. Two places read the same 5 variables until it is switched to `src.config`; out of scope for T13, to do when T18 needs it.
- `DB_PORT` that is not a number raises a plain `ValueError` from `int()`, not a message that names the variable. Not validated: `.env.example` gives the right value.
- The driver is fixed to MySQL. Changing the database means changing `config.py`.
