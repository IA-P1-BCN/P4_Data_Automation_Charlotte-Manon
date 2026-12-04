import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from load_olist import TABLES, convert_dates, load_table, main


def test_tables_mapping_has_the_9_mandatory_tables():
    assert len(TABLES) == 9
    assert sorted(TABLES.values()) == sorted([
        "customers", "orders", "order_items", "order_payments",
        "order_reviews", "products", "sellers", "geolocation",
        "categoria_traduccion",
    ])


def test_convert_dates_converts_date_columns_only():
    df = pd.DataFrame({
        "order_id": ["a1"],
        "order_purchase_timestamp": ["2018-01-02 10:00:00"],
        "shipping_limit_date": ["2018-01-05 11:30:00"],
    })

    out = convert_dates(df)

    assert pd.api.types.is_datetime64_any_dtype(out["order_purchase_timestamp"])
    assert pd.api.types.is_datetime64_any_dtype(out["shipping_limit_date"])
    assert not pd.api.types.is_datetime64_any_dtype(out["order_id"])


def test_convert_dates_does_not_modify_its_input():
    df = pd.DataFrame({"order_purchase_timestamp": ["2018-01-02 10:00:00"]})
    convert_dates(df)
    assert df["order_purchase_timestamp"].iloc[0] == "2018-01-02 10:00:00"


def test_load_table_writes_the_rows_and_returns_the_count():
    engine = create_engine("sqlite://")
    df = pd.DataFrame({"a": [1, 2, 3]})

    assert load_table(df, "t", engine) == 3
    assert pd.read_sql("SELECT COUNT(*) AS n FROM t", engine)["n"].iloc[0] == 3


def test_load_table_fails_when_the_table_has_fewer_rows_than_the_csv(monkeypatch):
    engine = create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE t (a INTEGER)"))  # exists but stays empty
    monkeypatch.setattr(pd.DataFrame, "to_sql", lambda self, name, con, **kw: None)  # writes nothing

    with pytest.raises(RuntimeError, match=r"t: 3 rows in the CSV but 0 in MySQL"):
        load_table(pd.DataFrame({"a": [1, 2, 3]}), "t", engine)


def test_main_reports_a_missing_csv_in_one_line(tmp_path, capsys):
    assert main(kaggle_dir=tmp_path, engine=create_engine("sqlite://")) == 1

    err = capsys.readouterr().err
    assert err.startswith("ERROR: ") and "olist_customers_dataset.csv" in err
    assert "Traceback" not in err
