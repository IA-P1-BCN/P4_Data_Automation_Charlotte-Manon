import pandas as pd
import pytest
from sqlalchemy.exc import ArgumentError, DatabaseError, OperationalError, ProgrammingError

import main
from src.olist_ETL import GrainValidationError


class _DriverError(Exception):
    errno = 2005  # what mysql-connector sets for "Unknown MySQL server host"


def _fake_datasets():
    return {
        "pedidos": pd.DataFrame({"order_id": ["a", "b"]}),
        "vendedores": pd.DataFrame({"seller_id": ["s1"]}),
        "catalogo_productos": pd.DataFrame({"order_id": ["a"], "order_item_id": [1]}),
    }


@pytest.fixture
def ok_pipeline(monkeypatch):
    monkeypatch.setattr(main, "build_datasets", lambda engine: _fake_datasets())
    monkeypatch.setattr(main, "validate_grain", lambda datasets, engine: None)


def test_run_writes_the_3_csv_and_returns_0(ok_pipeline, tmp_path, capsys):
    code = main.run(engine=object(), output_dir=tmp_path)

    assert code == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "catalogo_productos.csv",
        "pedidos.csv",
        "vendedores.csv",
    ]
    assert "3/3 CSV generated" in capsys.readouterr().out


def test_run_creates_the_output_folder_if_missing(ok_pipeline, tmp_path):
    out = tmp_path / "new_folder"

    assert main.run(engine=object(), output_dir=out) == 0
    assert (out / "pedidos.csv").exists()


def test_run_validation_failure_returns_1_and_writes_no_csv(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(main, "build_datasets", lambda engine: _fake_datasets())

    def fail(datasets, engine):
        raise GrainValidationError("pedidos: (order_id) is not unique, 2 duplicate row(s)")

    monkeypatch.setattr(main, "validate_grain", fail)

    code = main.run(engine=object(), output_dir=tmp_path)

    assert code == 1
    assert list(tmp_path.iterdir()) == []  # nothing written when a check fails
    err = capsys.readouterr().err
    assert "Validation failed" in err
    assert "order_id" in err


def test_run_mysql_connection_error_returns_1_with_a_clear_message(monkeypatch, tmp_path, capsys):
    def boom(engine):
        raise OperationalError("SELECT 1", {}, Exception("Can't connect"))

    monkeypatch.setattr(main, "build_datasets", boom)

    code = main.run(engine=object(), output_dir=tmp_path)

    assert code == 1
    assert "Cannot reach MySQL" in capsys.readouterr().err


def test_run_missing_env_variable_returns_1_and_names_it(monkeypatch, tmp_path, capsys):
    def no_env():
        raise ValueError("Missing environment variables: DB_HOST")

    monkeypatch.setattr(main, "get_db_url", no_env)

    code = main.run(output_dir=tmp_path)  # no engine given: run() builds it from .env

    assert code == 1
    assert "DB_HOST" in capsys.readouterr().err


def test_run_unknown_host_error_is_also_a_clear_message(monkeypatch, tmp_path, capsys):
    # the real driver raised DatabaseError (parent of OperationalError) for "Unknown MySQL server host"
    def boom(engine):
        raise DatabaseError("SELECT 1", {}, _DriverError("Unknown MySQL server host 'db'"))

    monkeypatch.setattr(main, "build_datasets", boom)

    code = main.run(engine=object(), output_dir=tmp_path)

    assert code == 1
    assert "Cannot reach MySQL" in capsys.readouterr().err


def test_run_failed_write_leaves_output_untouched_and_returns_1(ok_pipeline, tmp_path, monkeypatch, capsys):
    # stale files from a previous run, e.g. vendedores.csv is locked (open in Excel on Windows)
    for name in ["pedidos", "vendedores", "catalogo_productos"]:
        (tmp_path / f"{name}.csv").write_text("old")
    calls = []
    real_to_csv = pd.DataFrame.to_csv

    def fail_on_second(self, *args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise PermissionError("file is locked")
        return real_to_csv(self, *args, **kwargs)

    monkeypatch.setattr(pd.DataFrame, "to_csv", fail_on_second)

    code = main.run(engine=object(), output_dir=tmp_path)

    assert code == 1
    assert {p.name: p.read_text() for p in tmp_path.iterdir()} == {
        "pedidos.csv": "old",
        "vendedores.csv": "old",
        "catalogo_productos.csv": "old",
    }  # all 3 stale files kept, no temp file left behind
    err = capsys.readouterr().err
    assert "Cannot write" in err
    assert "Traceback" not in err


def test_run_unwritable_output_folder_returns_1(ok_pipeline, tmp_path, capsys):
    blocker = tmp_path / "output"
    blocker.write_text("I am a file, not a folder")

    code = main.run(engine=object(), output_dir=blocker)

    assert code == 1
    assert "Cannot write" in capsys.readouterr().err


def test_run_unwritable_target_is_detected_before_any_file_is_replaced(ok_pipeline, tmp_path, capsys):
    # a target that cannot be opened for writing (a locked file on Windows, here a folder)
    (tmp_path / "pedidos.csv").write_text("old")
    (tmp_path / "vendedores.csv").mkdir()

    code = main.run(engine=object(), output_dir=tmp_path)

    assert code == 1
    assert (tmp_path / "pedidos.csv").read_text() == "old"  # pedidos was NOT replaced first
    assert "Cannot write" in capsys.readouterr().err


def test_run_pandas_error_is_not_reported_as_a_configuration_error(monkeypatch, tmp_path, capsys):
    def boom(engine):
        raise ValueError("could not convert string to float: 'abc'")

    monkeypatch.setattr(main, "build_datasets", boom)

    code = main.run(engine=object(), output_dir=tmp_path)

    err = capsys.readouterr().err
    assert code == 1
    assert "Configuration error" not in err
    assert "Unexpected error (ValueError)" in err
    assert "could not convert" in err


def test_run_missing_table_says_to_load_olist_not_that_mysql_is_unreachable(monkeypatch, tmp_path, capsys):
    def boom(engine):
        raise ProgrammingError("SELECT 1", {}, Exception("Table 'olist.orders' doesn't exist"))

    monkeypatch.setattr(main, "build_datasets", boom)

    code = main.run(engine=object(), output_dir=tmp_path)

    err = capsys.readouterr().err
    assert code == 1
    assert "Cannot reach MySQL" not in err
    assert "Is Olist loaded" in err


def test_run_any_other_error_is_one_error_line_not_a_traceback(monkeypatch, tmp_path, capsys):
    def boom(engine):
        raise RuntimeError("boom")

    monkeypatch.setattr(main, "build_datasets", boom)

    code = main.run(engine=object(), output_dir=tmp_path)

    err = capsys.readouterr().err
    assert code == 1
    assert err.startswith("ERROR: Unexpected error (RuntimeError)")
    assert "Traceback" not in err


def test_run_malformed_database_url_gives_a_clear_message(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(main, "get_db_url", lambda: "x")

    def bad_engine(url):
        raise ArgumentError("Could not parse SQLAlchemy URL")

    monkeypatch.setattr(main, "create_engine", bad_engine)

    code = main.run(output_dir=tmp_path)

    err = capsys.readouterr().err
    assert code == 1
    assert "Invalid database settings" in err
    assert "Traceback" not in err


class _FakeEngine:
    def __init__(self):
        self.disposed = 0

    def dispose(self):
        self.disposed += 1


def test_run_disposes_the_engine_it_created_even_on_failure(monkeypatch, tmp_path):
    engine = _FakeEngine()
    monkeypatch.setattr(main, "get_db_url", lambda: "x")
    monkeypatch.setattr(main, "create_engine", lambda url: engine)

    def boom(e):
        raise RuntimeError("boom")

    monkeypatch.setattr(main, "build_datasets", boom)

    main.run(output_dir=tmp_path)

    assert engine.disposed == 1


def test_run_does_not_dispose_an_engine_it_was_given(ok_pipeline, tmp_path):
    engine = _FakeEngine()

    main.run(engine=engine, output_dir=tmp_path)

    assert engine.disposed == 0


def _pandas_wrapped(sa_error):
    """pandas.read_sql re-raises driver errors as its own DatabaseError, keeping the original as __cause__."""
    try:
        raise sa_error
    except Exception as e:
        try:
            raise pd.errors.DatabaseError("Execution failed on sql 'SELECT\n ...'") from e
        except pd.errors.DatabaseError as wrapped:
            return wrapped


def test_run_pandas_wrapped_missing_table_is_one_line_that_says_to_load_olist(monkeypatch, tmp_path, capsys):
    err_in = _pandas_wrapped(ProgrammingError("SELECT 1", {}, Exception("Table 'olist.orders' doesn't exist")))
    monkeypatch.setattr(main, "build_datasets", lambda engine: (_ for _ in ()).throw(err_in))

    code = main.run(engine=object(), output_dir=tmp_path)

    err = capsys.readouterr().err
    assert code == 1
    assert "Is Olist loaded" in err
    assert "Unexpected error" not in err
    assert len(err.strip().splitlines()) == 1


def test_run_pandas_wrapped_connection_error_says_cannot_reach_mysql(monkeypatch, tmp_path, capsys):
    err_in = _pandas_wrapped(OperationalError("SELECT 1", {}, Exception("Can't connect")))
    monkeypatch.setattr(main, "build_datasets", lambda engine: (_ for _ in ()).throw(err_in))

    code = main.run(engine=object(), output_dir=tmp_path)

    assert code == 1
    assert "Cannot reach MySQL" in capsys.readouterr().err


def test_run_pandas_error_without_database_cause_is_one_unexpected_error_line(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(main, "build_datasets", lambda engine: (_ for _ in ()).throw(pd.errors.DatabaseError("a\nb")))

    code = main.run(engine=object(), output_dir=tmp_path)

    err = capsys.readouterr().err
    assert code == 1
    assert err.startswith("ERROR: Unexpected error (DatabaseError)")
    assert len(err.strip().splitlines()) == 1


def test_run_any_other_multiline_error_is_collapsed_to_one_line(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(main, "build_datasets", lambda engine: (_ for _ in ()).throw(RuntimeError("a\nb")))

    code = main.run(engine=object(), output_dir=tmp_path)

    err = capsys.readouterr().err
    assert code == 1
    assert err.strip() == "ERROR: Unexpected error (RuntimeError): a b"
