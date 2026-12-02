from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

from src.config import get_db_url

SQL_FILE = Path(__file__).parent.parent / "queries" / "vendedores.sql"
CONTRACT_COLUMNS = [
    "seller_id", "seller_state", "n_orders", "n_items", "revenue", "avg_review_score",
]


@pytest.fixture(scope="module")
def engine():
    """Engine on the loaded Olist database; these tests are skipped where there is none (CI)."""
    try:
        engine = create_engine(get_db_url())
        engine.connect().close()
    except (ValueError, SQLAlchemyError) as error:
        pytest.skip(f"no MySQL database with the Olist data ({error.__class__.__name__}): run with docker compose")
    return engine


@pytest.fixture(scope="module")
def vendedores(engine):
    return pd.read_sql(SQL_FILE.read_text(), engine)


def test_columns_match_the_contract(vendedores):
    assert list(vendedores.columns) == CONTRACT_COLUMNS


def test_seller_id_is_unique(vendedores):
    assert vendedores["seller_id"].is_unique

def test_avg_review_score_counts_each_seller_order_pair_once(vendedores, engine):
    pairs = pd.read_sql(
        "SELECT DISTINCT seller_id, order_id FROM order_items", engine
    )
    scores = pd.read_sql(
        "SELECT order_id, AVG(review_score) AS score "
        "FROM order_reviews GROUP BY order_id",
        engine,
    )
    expected = (
        pairs.merge(scores, on="order_id", how="left")
        .groupby("seller_id")["score"]
        .mean()
    )

    actual = vendedores.set_index("seller_id")["avg_review_score"].astype(float)

    pd.testing.assert_series_equal(
        actual.sort_index(), expected.sort_index(),
        check_names=False, rtol=1e-6,
    )