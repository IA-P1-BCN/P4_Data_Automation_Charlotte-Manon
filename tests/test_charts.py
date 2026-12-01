"""Dashboard charts (T27 customers, T28 states) on small fixed pedidos samples, checked by hand."""

import pandas as pd
import pytest

from charts import (ONE_TIME, REPEAT, customer_headline, customer_segments, customer_segments_figure,
                    customer_segments_table, revenue_by_state, state_revenue_figure, state_revenue_headline,
                    state_revenue_table)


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


# --- Revenue by state (T28) -----------------------------------------------------------------------------

def make_state_pedidos(orders: list[tuple[str, float]]) -> pd.DataFrame:
    return pd.DataFrame(orders, columns=["customer_state", "payment_total"]).astype(
        {"customer_state": "string", "payment_total": "float64"})


@pytest.fixture
def states() -> pd.DataFrame:
    # Revenue 600: SP 300 (2 orders), RJ 150, MG 100, RS 50.
    return revenue_by_state(make_state_pedidos(
        [("RS", 50.0), ("SP", 100.0), ("MG", 100.0), ("SP", 200.0), ("RJ", 150.0)]))


def test_states_sorted_by_revenue_with_their_figures(states):
    assert list(states.index) == ["SP", "RJ", "MG", "RS"]
    assert list(states["revenue"]) == pytest.approx([300, 150, 100, 50])
    assert list(states["share"]) == pytest.approx([0.5, 0.25, 1 / 6, 1 / 12])
    assert list(states["orders"]) == [2, 1, 1, 1]
    assert states.loc["SP", "average_ticket"] == pytest.approx(150)
    assert states.loc["SP", "name"] == "São Paulo"


def test_state_headline_states_the_concentration(states):
    assert state_revenue_headline(states) == ("3 states bring 91.7 % of revenue", "São Paulo alone: 50.0 %")


def test_state_headline_with_three_states_or_fewer():
    states = revenue_by_state(make_state_pedidos([("SP", 300.0), ("RJ", 150.0)]))
    assert state_revenue_headline(states) == ("São Paulo brings 66.7 % of the selected states' revenue", None)


def test_state_headline_with_a_single_state():
    states = revenue_by_state(make_state_pedidos([("MG", 80.0), ("MG", 20.0)]))
    assert state_revenue_headline(states) == ("All revenue in this selection comes from Minas Gerais", None)


def test_state_figure_highlights_and_labels_the_top_three(states):
    bar = state_revenue_figure(states, theme="light").data[0]

    assert list(bar.marker.color) == ["#257de0", "#257de0", "#257de0", "#8c8c8c"]
    assert list(bar.text) == ["50.0 %", "25.0 %", "16.7 %", ""]
    assert list(bar.customdata[0]) == ["São Paulo", "R$ 300", "50.0 %", "2", "R$ 150"]


def test_state_figure_puts_the_highest_revenue_on_top(states):
    figure = state_revenue_figure(states)
    assert list(figure.layout.yaxis.categoryarray) == ["RS", "MG", "RJ", "SP"]
    assert figure.layout.xaxis.title.text == "Revenue (R$)"


def test_state_table_follows_the_bar_order(states):
    table = state_revenue_table(states)
    assert list(table.index) == ["SP", "RJ", "MG", "RS"]
    assert table.loc["RJ"].to_dict() == {
        "State": "Rio de Janeiro", "Revenue": "R$ 150", "Share": "25.0 %", "Orders": "1", "Average ticket": "R$ 150",
    }
