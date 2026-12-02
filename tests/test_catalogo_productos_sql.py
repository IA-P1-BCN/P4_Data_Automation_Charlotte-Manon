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
