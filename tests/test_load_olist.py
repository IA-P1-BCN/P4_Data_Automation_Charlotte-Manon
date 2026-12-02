import pandas as pd

from load_olist import TABLES, convert_dates, db_url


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


def test_db_url_reads_the_environment(monkeypatch):
    monkeypatch.setenv("DB_HOST", "db")
    monkeypatch.setenv("DB_PORT", "3306")
    monkeypatch.setenv("DB_USER", "root")
    monkeypatch.setenv("DB_PASSWORD", "p@ss/word")
    monkeypatch.setenv("DB_NAME", "olist")

    url = db_url()

    assert (url.host, url.port, url.username, url.database) == ("db", 3306, "root", "olist")
    assert url.password == "p@ss/word"
