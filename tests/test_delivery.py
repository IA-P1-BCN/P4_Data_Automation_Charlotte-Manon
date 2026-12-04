"""Delivery and satisfaction tab (T39) on small fixed pedidos samples, checked by hand."""

import pandas as pd
import pytest

from delivery import (
    LATE,
    ON_TIME,
    can_compare,
    delivered_orders,
    late_orders_figure,
    late_ranking_table,
    late_rate_figure,
    late_rate_ranking,
    left_out_caption,
    missing_review_caption,
    overall_late_rate,
    review_figure,
    review_gap_headline,
    review_table,
    score_by_band,
    score_by_lateness,
    scored_orders,
    small_group_caption,
)


def make_orders(rows: list[tuple]) -> pd.DataFrame:
    """Rows of (customer_state, delivery_days, is_late, review_score); None means empty (not delivered)."""
    return pd.DataFrame(rows, columns=["customer_state", "delivery_days", "is_late", "review_score"]).astype(
        {"delivery_days": "Int64", "is_late": "Int64", "review_score": "float64"})


@pytest.fixture
def delivered() -> pd.DataFrame:
    # 4 on time (scores 5, 5, 4, 5), 2 late (1 and 2), one delivered order without a review.
    return delivered_orders(make_orders([
        ("SP", 5, 0, 5.0), ("SP", 7, 0, 5.0), ("SP", 10, 0, 4.0), ("RJ", 14, 0, 5.0),
        ("RJ", 25, 1, 1.0), ("SP", 40, 1, 2.0), ("SP", 9, 0, None),
        ("SP", None, None, 3.0),  # not delivered
    ]))


def test_delivered_orders_leave_out_the_undelivered():
    orders = make_orders([("SP", 5, 0, 5.0), ("SP", None, None, 3.0)])
    assert len(delivered_orders(orders)) == 1


def test_scored_orders_count_the_missing_reviews(delivered):
    scored, left_out = scored_orders(delivered)
    assert len(scored) == 6
    assert left_out == 1


def test_score_by_lateness(delivered):
    scored, _ = scored_orders(delivered)
    summary = score_by_lateness(scored)
    assert list(summary.index) == [ON_TIME, LATE]
    assert summary.loc[ON_TIME, "score"] == pytest.approx(4.75)  # (5 + 5 + 4 + 5) / 4
    assert summary.loc[LATE, "score"] == pytest.approx(1.5)
    assert list(summary["orders"]) == [4, 2]


def test_score_by_band_puts_each_edge_in_its_band(delivered):
    scored, _ = scored_orders(delivered)
    summary = score_by_band(scored)
    # 5 and 7 days -> up to 7; 10 and 14 -> 8-14; none in 15-21; 25 and 40 -> 22 or more
    assert list(summary["orders"]) == [2, 2, 0, 2]
    assert summary["score"].iloc[0] == pytest.approx(5.0)
    assert summary["score"].iloc[1] == pytest.approx(4.5)
    assert pd.isna(summary["score"].iloc[2])
    assert summary["score"].iloc[3] == pytest.approx(1.5)


def test_can_compare_needs_enough_orders_with_both_groups():
    enough = make_orders([("SP", 5, index % 2, 4.0) for index in range(40)])
    assert can_compare(enough)
    assert not can_compare(enough.head(10))
    assert not can_compare(make_orders([("SP", 5, 0, 4.0)] * 40))  # none late


def test_gap_headline_says_which_way_the_gap_goes():
    def summary(on_time, late):
        return pd.DataFrame({"score": [on_time, late], "orders": [10, 10]}, index=[ON_TIME, LATE])

    assert review_gap_headline(summary(4.2, 2.3)) == "Late orders score 1.9 points lower: 2.3 vs 4.2"
    assert review_gap_headline(summary(3.0, 3.5)) == "Late orders score 0.5 points higher: 3.5 vs 3.0"
    assert review_gap_headline(summary(4.0, 4.02)).startswith("Late and on-time orders get the same")


def test_missing_review_caption():
    assert missing_review_caption(0) is None
    assert missing_review_caption(1) == "1 delivered order without a review left out of the averages."
    assert missing_review_caption(1200) == "1,200 delivered orders without a review left out of the averages."


def test_review_figure_and_table(delivered):
    scored, _ = scored_orders(delivered)
    by_lateness, by_band = score_by_lateness(scored), score_by_band(scored)

    figure = review_figure(by_lateness, by_band)
    table = review_table(by_lateness, by_band)

    assert len(figure.data) == 2
    assert figure.layout.title.text == "Late orders score 3.2 points lower: 1.5 vs 4.8"
    assert len(table) == 6
    assert table.loc[("Delivery time", "15–21 days"), "Average score"] == "–"


@pytest.fixture
def states() -> pd.DataFrame:
    rows = ([("SP", 5, 1, 4.0)] * 10 + [("SP", 5, 0, 4.0)] * 90        # SP: 100 delivered, 10 late (10 %)
            + [("RJ", 5, 1, 4.0)] * 30 + [("RJ", 5, 0, 4.0)] * 70      # RJ: 100 delivered, 30 late (30 %)
            + [("AC", 5, 1, 4.0)] * 9 + [("AC", 5, 0, 4.0)] * 1)       # AC: 10 delivered, 90 % late, too few
    return delivered_orders(make_orders(rows))


def test_late_rate_ranking_leaves_out_small_states_and_counts_them(states):
    ranking, left_out = late_rate_ranking(states)

    assert list(ranking.index) == ["RJ", "SP"]
    assert list(ranking["late_rate"]) == pytest.approx([0.3, 0.1])
    assert list(ranking["late_orders"]) == [30, 10]
    assert left_out == 1


def test_late_rate_ranking_keeps_the_n_worst(states):
    ranking, _ = late_rate_ranking(states, min_orders=1, n=2)
    assert list(ranking.index) == ["AC", "RJ"]


def test_late_rate_ranking_can_be_empty():
    ranking, left_out = late_rate_ranking(delivered_orders(make_orders([("SP", 5, 0, 4.0)])))
    assert ranking.empty
    assert left_out == 1


def test_left_out_caption():
    assert left_out_caption(0) is None
    assert left_out_caption(1) == "1 state left out: fewer than 100 delivered orders, too few for a reliable rate."
    assert left_out_caption(3).startswith("3 states left out")


def test_state_figures_share_the_order_and_state_the_insight(states):
    ranking, _ = late_rate_ranking(states)

    rate = late_rate_figure(ranking, overall_late_rate(states))
    orders = late_orders_figure(ranking, states)

    assert list(rate.data[0].y) == list(orders.data[0].y) == ["RJ", "SP"]
    assert rate.layout.title.text == "Rio de Janeiro has the highest late rate: 30.0 % of its deliveries"
    assert rate.layout.title.subtitle.text == "All delivered orders of the selection: 23.3 % late"
    assert orders.layout.title.text == "These 2 states hold 81.6 % of the late orders"  # 40 of 49


def test_late_ranking_table_follows_the_bars(states):
    ranking, _ = late_rate_ranking(states)
    table = late_ranking_table(ranking)
    assert list(table.index) == ["RJ", "SP"]
    assert list(table["Late rate"]) == ["30.0 %", "10.0 %"]


def test_small_group_caption_names_the_thin_bar():
    def summary(on_time_orders, late_orders):
        return pd.DataFrame({"score": [4.0, 2.0], "orders": [on_time_orders, late_orders]}, index=[ON_TIME, LATE])

    assert small_group_caption(summary(261, 3)) == (
        "Small sample: the late (3) bar rests on fewer than 30 reviewed orders, read the gap as indicative.")
    assert small_group_caption(summary(12, 5)) == (
        "Small sample: the on time (12) and late (5) bar rests on fewer than 30 reviewed orders, "
        "read the gap as indicative.")
    assert small_group_caption(summary(100, 40)) is None
