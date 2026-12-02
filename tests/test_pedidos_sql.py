from pathlib import Path

import pandas as pd
import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from src.config import get_db_url

load_dotenv()

SQL = (Path(__file__).parent.parent / "queries" / "pedidos.sql").read_text()

CONTRACT_COLUMNS = [
    "order_id",
    "customer_unique_id",
    "customer_state",
    "purchase_date",
    "purchase_year",
    "purchase_month",
    "order_status",
    "payment_total",
    "delivery_days",
    "is_late",
    "review_score",
]


@pytest.fixture(scope="module")
def engine():
    try:
        eng = create_engine(get_db_url())
        with eng.connect() as conn:
            conn.execute(text("SELECT 1 FROM orders LIMIT 1"))
    except Exception as exc:  # no env vars, no DB, tables not loaded yet
        pytest.skip(f"MySQL with the Olist tables is not available: {exc}")
    return eng


@pytest.fixture(scope="module")
def pedidos(engine):
    return pd.read_sql(text(SQL), engine)


def scalar(engine, query):
    with engine.connect() as conn:
        return conn.execute(text(query)).scalar()


def test_pedidos_returns_one_row_per_order(engine, pedidos):
    assert len(pedidos) == scalar(engine, "SELECT COUNT(*) FROM orders") == 99441


def test_pedidos_order_id_is_unique(pedidos):
    assert pedidos["order_id"].is_unique


def test_pedidos_revenue_matches_payments(engine, pedidos):
    expected = scalar(engine, "SELECT SUM(payment_value) FROM order_payments")
    assert pedidos["payment_total"].sum() == pytest.approx(float(expected), abs=0.01)


def order_ids(engine, query):
    return set(pd.read_sql(text(query), engine)["order_id"])


def test_pedidos_payment_total_is_zero_without_payment(engine, pedidos):
    # an order is at 0 if it has no payment row, or if its payments sum to 0 (vouchers)
    expected = order_ids(
        engine,
        "SELECT o.order_id FROM orders o "
        "LEFT JOIN order_payments p ON p.order_id = o.order_id "
        "GROUP BY o.order_id HAVING COALESCE(SUM(p.payment_value), 0) = 0",
    )
    assert pedidos["payment_total"].notna().all()
    assert set(pedidos.loc[pedidos["payment_total"] == 0, "order_id"]) == expected


def test_pedidos_review_score_is_null_without_review(engine, pedidos):
    no_review = scalar(
        engine,
        "SELECT COUNT(*) FROM orders o "
        "WHERE NOT EXISTS (SELECT 1 FROM order_reviews r WHERE r.order_id = o.order_id)",
    )
    assert pedidos["review_score"].isna().sum() == no_review


def test_pedidos_columns_match_contract(pedidos):
    assert list(pedidos.columns) == CONTRACT_COLUMNS


def test_pedidos_delivery_fields_are_null_exactly_when_not_delivered(engine, pedidos):
    not_delivered = order_ids(engine, "SELECT order_id FROM orders WHERE order_delivered_customer_date IS NULL")
    assert set(pedidos.loc[pedidos["delivery_days"].isna(), "order_id"]) == not_delivered
    assert set(pedidos.loc[pedidos["is_late"].isna(), "order_id"]) == not_delivered


def test_pedidos_is_late_compares_dates_not_timestamps(engine, pedidos):
    # delivered on the estimated day (any hour) is on time
    expected = scalar(
        engine,
        "SELECT COUNT(*) FROM orders "
        "WHERE DATE(order_delivered_customer_date) > DATE(order_estimated_delivery_date)",
    )
    assert pedidos["is_late"].sum() == expected
