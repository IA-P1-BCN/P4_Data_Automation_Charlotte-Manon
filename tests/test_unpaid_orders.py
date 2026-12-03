"""Orders with no payment (empty payment_total, #145): they count as orders but not in Average ticket.

README 5.5: payment_total is empty for an order with no payment row. Total revenue is unchanged (a sum skips
empty values); Average ticket is revenue / orders WITH a payment.
"""

import pandas as pd
import pytest

from charts import growth_headline, monthly_trend, revenue_by_state
from kpis import average_ticket, order_count, total_revenue
from tables import state_summary

NO_PAYMENT = float("nan")


def orders(rows: list[tuple]) -> pd.DataFrame:
    """rows: (state, year, month, payment_total)."""
    return pd.DataFrame(rows, columns=["customer_state", "purchase_year", "purchase_month", "payment_total"]).astype(
        {"customer_state": "string", "purchase_year": "Int64", "purchase_month": "Int64", "payment_total": "float64"})


@pytest.fixture
def pedidos() -> pd.DataFrame:
    # SP: 100 + 300 paid, 1 unpaid. RJ: one unpaid order only.
    return orders([
        ("SP", 2018, 1, 100.0),
        ("SP", 2018, 1, 300.0),
        ("SP", 2018, 2, NO_PAYMENT),
        ("RJ", 2018, 2, NO_PAYMENT),
    ])


def test_orders_count_every_order_and_revenue_ignores_the_unpaid_ones(pedidos):
    assert order_count(pedidos) == 4
    assert total_revenue(pedidos) == pytest.approx(400.0)


def test_average_ticket_divides_by_the_orders_with_a_payment(pedidos):
    assert average_ticket(pedidos) == pytest.approx(200.0)  # 400 / 2 paid orders, not 400 / 4


def test_average_ticket_is_missing_when_no_order_has_a_payment():
    assert pd.isna(average_ticket(orders([("SP", 2018, 1, NO_PAYMENT)])))
    assert pd.isna(average_ticket(orders([])))


def test_state_table_counts_unpaid_orders_but_averages_paid_ones(pedidos):
    states = revenue_by_state(pedidos)

    assert states.loc["SP", "orders"] == 3
    assert states.loc["SP", "average_ticket"] == pytest.approx(200.0)
    assert states.loc["RJ", "orders"] == 1
    assert states.loc["RJ", "revenue"] == 0
    assert pd.isna(states.loc["RJ", "average_ticket"])  # a state with only unpaid orders has no average


def test_monthly_trend_counts_unpaid_orders_but_averages_paid_ones(pedidos):
    monthly = monthly_trend(pedidos)

    assert monthly["orders"].tolist() == [2, 2]
    assert monthly.iloc[0]["average_ticket"] == pytest.approx(200.0)
    assert pd.isna(monthly.iloc[1]["average_ticket"])  # February: only unpaid orders


def test_growth_headline_compares_tickets_of_paid_orders():
    # January 2017: 2 paid orders of 100. January 2018: the same 2 plus 2 unpaid orders.
    pedidos = orders([
        ("SP", 2017, 1, 100.0), ("SP", 2017, 1, 100.0),
        ("SP", 2018, 1, 100.0), ("SP", 2018, 1, 100.0), ("SP", 2018, 1, NO_PAYMENT), ("SP", 2018, 1, NO_PAYMENT),
    ])

    _, driver = growth_headline(monthly_trend(pedidos))

    assert driver == "Driven by more orders (+100 %), not bigger baskets (+0 %)"


def test_summary_table_averages_the_paid_orders_of_each_state(pedidos):
    summary = state_summary(pedidos.assign(
        is_late=pd.array([0, 0, None, None], dtype="Int64"),
        delivery_days=pd.array([5, 5, None, None], dtype="Int64"),
        review_score=[5.0, 5.0, None, None],
    )).set_index("State")

    assert summary.loc["SP", "Orders"] == 3
    assert summary.loc["SP", "Average ticket (R$)"] == pytest.approx(200.0)
    assert pd.isna(summary.loc["RJ", "Average ticket (R$)"])


@pytest.mark.parametrize("rows", [
    # earlier months hold only unpaid orders
    [("SP", 2017, 1, NO_PAYMENT), ("SP", 2018, 1, 100.0)],
    # latest months hold only unpaid orders
    [("SP", 2017, 1, 100.0), ("SP", 2018, 1, NO_PAYMENT)],
    # both
    [("SP", 2017, 1, NO_PAYMENT), ("SP", 2018, 1, NO_PAYMENT)],
])
def test_growth_headline_without_paid_orders_to_compare_gives_no_driver(rows):
    title, driver = growth_headline(monthly_trend(orders(rows)))

    assert driver is None  # same answer as when there is nothing to compare, and no crash
    assert "nan" not in title.lower() and "inf" not in title.lower()
