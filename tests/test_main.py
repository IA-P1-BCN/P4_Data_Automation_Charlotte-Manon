import pandas as pd
import pytest
from sqlalchemy.exc import DatabaseError, OperationalError

import main
from src.olist_ETL import GrainValidationError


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
        raise DatabaseError("SELECT 1", {}, Exception("Unknown MySQL server host 'db'"))

    monkeypatch.setattr(main, "build_datasets", boom)

    code = main.run(engine=object(), output_dir=tmp_path)

    assert code == 1
    assert "Cannot reach MySQL" in capsys.readouterr().err
