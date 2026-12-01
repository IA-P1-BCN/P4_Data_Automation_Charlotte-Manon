"""Customer segments chart (T27) on small fixed pedidos samples, checked by hand."""

import pandas as pd
import pytest

from charts import (ONE_TIME, REPEAT, customer_headline, customer_segments, customer_segments_figure,
                    customer_segments_table)


def make_pedidos(orders: list[tuple[str, float]]) -> pd.DataFrame:
    return pd.DataFrame(orders, columns=["customer_unique_id", "payment_total"]).astype(
        {"customer_unique_id": "string", "payment_total": "float64"})


@pytest.fixture
def segments() -> pd.DataFrame:
    # A orders twice (repeat); B and C once. Revenue 500: A 300, B 50, C 150.
    return customer_segments(make_pedidos([("A", 100.0), ("A", 200.0), ("B", 50.0), ("C", 150.0)]))


def test_segment_figures(segments):
    assert segments.loc[ONE_TIME, "customers"] == 2
    assert segments.loc[REPEAT, "customers"] == 1
    assert segments.loc[ONE_TIME, "revenue"] == pytest.approx(200.0)
    assert segments.loc[REPEAT, "revenue"] == pytest.approx(300.0)
    assert segments.loc[REPEAT, "customer_share"] == pytest.approx(1 / 3)
    assert segments.loc[REPEAT, "revenue_share"] == pytest.approx(0.6)
    assert segments.loc[ONE_TIME, "revenue_per_customer"] == pytest.approx(100.0)
    assert segments.loc[REPEAT, "revenue_per_customer"] == pytest.approx(300.0)


def test_shares_add_up_to_one(segments):
    assert segments["customer_share"].sum() == pytest.approx(1)
    assert segments["revenue_share"].sum() == pytest.approx(1)


def test_headline_states_the_insight(segments):
    assert customer_headline(segments) == (
        "Repeat customers are 33.3 % of buyers but 60.0 % of revenue",
        "Each spends R$ 300 on average, vs R$ 100 for a one-time customer",
    )


def test_headline_when_repeat_customers_bring_less_than_their_share():
    segments = customer_segments(make_pedidos([("A", 10.0), ("A", 10.0), ("B", 100.0)]))
    title, _ = customer_headline(segments)
    assert title == "Repeat customers are 50.0 % of buyers and only 16.7 % of revenue"


def test_no_repeat_customer():
    segments = customer_segments(make_pedidos([("A", 100.0), ("B", 50.0)]))

    assert segments.loc[REPEAT, "customers"] == 0
    assert segments.loc[REPEAT, "customer_share"] == 0
    assert segments.loc[REPEAT, "revenue_share"] == 0
    assert customer_headline(segments) == ("No repeat customer in this selection", None)
    table = customer_segments_table(segments)
    assert table.loc[REPEAT, "Share of customers"] == "0.0 %"
    assert "nan" not in table.to_string().lower()


def test_table_matches_bar_labels(segments):
    table = customer_segments_table(segments)
    assert table.loc[ONE_TIME].to_dict() == {
        "Customers": "2", "Share of customers": "66.7 %", "Revenue": "R$ 200",
        "Share of revenue": "40.0 %", "Revenue per customer": "R$ 100",
    }


def test_figure_has_one_bar_per_segment_and_measure(segments):
    figure = customer_segments_figure(segments, theme="dark")

    assert [trace.name for trace in figure.data] == ["Share of revenue", "Share of customers"]
    customers = figure.data[1]
    assert list(customers.y) == [ONE_TIME, REPEAT]
    assert list(customers.x) == pytest.approx([200 / 3, 100 / 3])
    assert customers.marker.color == "#338ced"
    assert figure.layout.title.text == "Repeat customers are 33.3 % of buyers but 60.0 % of revenue"
    assert figure.layout.xaxis.title.text == "Share of total (%)"
