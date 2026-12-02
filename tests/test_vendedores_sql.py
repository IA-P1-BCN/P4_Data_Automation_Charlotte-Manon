from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from src.config import get_db_url

SQL_FILE = Path(__file__).parent.parent / "queries" / "vendedores.sql"
CONTRACT_COLUMNS = [
    "seller_id", "seller_state", "n_orders", "n_items", "revenue", "avg_review_score",
]


@pytest.fixture(scope="module")
def engine():
    """Engine on the loaded Olist database; these tests are skipped where there is none (CI)."""
    try:
        eng = create_engine(get_db_url())
        with eng.connect() as conn:
            conn.execute(text("SELECT 1 FROM sellers LIMIT 1"))
    except Exception as exc:  # no env vars, no DB, tables not loaded yet
        pytest.skip(f"MySQL with the Olist tables is not available: {exc}")
    return eng


@pytest.fixture(scope="module")
def vendedores(engine):
    return pd.read_sql(text(SQL_FILE.read_text()), engine)


def scalar(engine, query):
    with engine.connect() as conn:
        return conn.execute(text(query)).scalar()


def test_columns_match_the_contract(vendedores):
    assert list(vendedores.columns) == CONTRACT_COLUMNS


def test_seller_id_is_unique(vendedores):
    assert vendedores["seller_id"].is_unique


def test_at_most_one_row_per_seller_of_the_sellers_table(vendedores, engine):
    assert len(vendedores) <= scalar(engine, "SELECT COUNT(*) FROM sellers")


def test_revenue_adds_up_to_the_item_prices(vendedores, engine):
    expected = scalar(engine, "SELECT SUM(price) FROM order_items")

    assert float(vendedores["revenue"].sum()) == pytest.approx(float(expected), rel=1e-9)


def test_n_items_adds_up_to_the_order_items_rows(vendedores, engine):
    assert int(vendedores["n_items"].sum()) == scalar(engine, "SELECT COUNT(*) FROM order_items")


def test_avg_review_score_is_null_only_for_sellers_without_any_review(vendedores, engine):
    without_review = pd.read_sql(text(
        "SELECT s.seller_id FROM sellers s "
        "WHERE EXISTS (SELECT 1 FROM order_items oi WHERE oi.seller_id = s.seller_id) "
        "AND NOT EXISTS (SELECT 1 FROM order_items oi JOIN order_reviews r ON r.order_id = oi.order_id "
        "WHERE oi.seller_id = s.seller_id)"), engine)

    null_scores = vendedores.loc[vendedores["avg_review_score"].isna(), "seller_id"]

    assert set(null_scores) == set(without_review["seller_id"])


def test_avg_review_score_counts_each_seller_order_pair_once(vendedores, engine):
    pairs = pd.read_sql(
        text("SELECT DISTINCT seller_id, order_id FROM order_items"), engine
    )
    scores = pd.read_sql(
        text("SELECT order_id, AVG(review_score) AS score FROM order_reviews GROUP BY order_id"),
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
