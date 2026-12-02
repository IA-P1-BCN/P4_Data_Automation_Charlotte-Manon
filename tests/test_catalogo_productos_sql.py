from pathlib import Path

import pandas as pd
import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from src.config import get_db_url

load_dotenv()

SQL = (Path(__file__).parent.parent / "queries" / "catalogo_productos.sql").read_text()

CONTRACT_COLUMNS = [
    "order_id",
    "order_item_id",
    "category_en",
    "seller_id",
    "price",
    "freight_value",
    "purchase_year",
    "customer_state",
]


@pytest.fixture(scope="module")
def engine():
    try:
        eng = create_engine(get_db_url())
        with eng.connect() as conn:
            conn.execute(text("SELECT 1 FROM order_items LIMIT 1"))
    except Exception as exc:
        pytest.skip(f"MySQL with the Olist tables is not available: {exc}")
    return eng


@pytest.fixture(scope="module")
def catalogo(engine):
    return pd.read_sql(text(SQL), engine)


def test_catalogo_has_one_row_per_item(catalogo):
    assert len(catalogo) == 112650
    assert not catalogo.duplicated(["order_id", "order_item_id"]).any()


def test_catalogo_category_en_is_never_null(catalogo):
    assert catalogo["category_en"].notna().all()


def test_catalogo_columns_match_contract(catalogo):
    assert list(catalogo.columns) == CONTRACT_COLUMNS


@pytest.fixture(scope="module")
def categories(engine, catalogo):
    # what each item should show, rebuilt from the raw tables: Portuguese name (pt)
    # and its English translation (en), next to the query result
    raw = pd.read_sql(
        text(
            "SELECT oi.order_id, oi.order_item_id, "
            "p.product_category_name AS pt, t.product_category_name_english AS en "
            "FROM order_items oi "
            "LEFT JOIN products p ON p.product_id = oi.product_id "
            "LEFT JOIN categoria_traduccion t ON t.product_category_name = p.product_category_name"
        ),
        engine,
    )
    return raw.merge(catalogo[["order_id", "order_item_id", "category_en"]], on=["order_id", "order_item_id"])


def test_catalogo_category_en_is_the_english_name_when_translated(categories):
    translated = categories[categories["en"].notna()]
    assert len(translated) > 0
    assert (translated["category_en"] == translated["en"]).all()


def test_catalogo_category_en_falls_back_to_portuguese_without_translation(categories):
    untranslated = categories[categories["pt"].notna() & categories["en"].isna()]
    assert len(untranslated) > 0  # the 2 untranslated categories, otherwise this test proves nothing
    assert (untranslated["category_en"] == untranslated["pt"]).all()


def test_catalogo_category_en_is_unknown_exactly_without_category(catalogo, categories):
    no_category = categories[categories["pt"].isna()]
    assert len(no_category) > 0
    assert (no_category["category_en"] == "unknown").all()
    assert (catalogo["category_en"] == "unknown").sum() == len(no_category)


def test_catalogo_category_en_is_never_an_empty_string(catalogo):
    assert (catalogo["category_en"].str.strip() != "").all()


def test_catalogo_money_totals_match_order_items(engine, catalogo):
    with engine.connect() as conn:
        price, freight = conn.execute(text("SELECT SUM(price), SUM(freight_value) FROM order_items")).one()
    assert catalogo["price"].sum() == pytest.approx(float(price), abs=0.01)
    assert catalogo["freight_value"].sum() == pytest.approx(float(freight), abs=0.01)
