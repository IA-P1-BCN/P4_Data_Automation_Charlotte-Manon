"""Dashboard charts (T27 customers, T28 states, T29 months) on small fixed pedidos samples, checked by hand."""

import pandas as pd
import pytest

from charts import (
    ONE_TIME,
    REPEAT,
    customer_headline,
    customer_segments,
    customer_segments_figure,
    customer_segments_table,
    growth_headline,
    hidden_months_caption,
    monthly_trend,
    monthly_trend_figure,
    monthly_trend_table,
    ranking_table,
    revenue_by_state,
    state_map_figure,
    state_revenue_figure,
    state_revenue_headline,
    state_revenue_table,
    toggle_state,
    top_categories,
    top_categories_figure,
    top_sellers,
    top_sellers_figure,
    trim_sparse_edges,
)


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


# --- Orders and revenue over time (T29) ----------------------------------------------------------------

def make_monthly_pedidos(months: list[tuple[int, int, int, float]]) -> pd.DataFrame:
    """(year, month, number of orders, amount of each order) -> one row per order."""
    rows = [(year, month, amount) for year, month, count, amount in months for _ in range(count)]
    return pd.DataFrame(rows, columns=["purchase_year", "purchase_month", "payment_total"]).astype(
        {"purchase_year": "Int64", "purchase_month": "Int64", "payment_total": "float64"})


def month(text: str) -> pd.Period:
    return pd.Period(text, freq="M")


@pytest.fixture
def two_years() -> pd.DataFrame:
    # Jan–Feb 2018 vs Jan–Feb 2017: orders 3 -> 6, ticket 100 -> 101, revenue 300 -> 606. Mar–Dec 2017 empty.
    return monthly_trend(make_monthly_pedidos(
        [(2017, 1, 2, 100.0), (2017, 2, 1, 100.0), (2018, 1, 4, 100.0), (2018, 2, 2, 103.0)]))


def test_monthly_figures_and_empty_months_inside_the_period(two_years):
    assert two_years.index[0] == month("2017-01") and two_years.index[-1] == month("2018-02")
    assert len(two_years) == 14
    assert two_years.loc[month("2018-02"), "revenue"] == pytest.approx(206)
    assert two_years.loc[month("2018-01"), "orders"] == 4
    assert two_years.loc[month("2017-06"), "orders"] == 0
    assert pd.isna(two_years.loc[month("2017-06"), "average_ticket"])
    assert monthly_trend_table(two_years).loc["Jun 2017"].to_dict() == {
        "Orders": "0", "Revenue": "R$ 0", "Average ticket": "—"}


def test_sparse_edges_are_hidden_and_named():
    # Busiest month has 40 orders, so the threshold is 2: Oct–Nov 2016 and Feb 2017 are hidden.
    monthly = monthly_trend(make_monthly_pedidos(
        [(2016, 10, 1, 10.0), (2016, 12, 30, 10.0), (2017, 1, 40, 10.0), (2017, 2, 1, 10.0)]))
    shown, hidden = trim_sparse_edges(monthly)

    assert list(shown.index) == [month("2016-12"), month("2017-01")]
    assert hidden == [(month("2016-10"), month("2016-11")), (month("2017-02"), month("2017-02"))]
    assert hidden_months_caption(hidden) == (
        "Hidden at the edges, with fewer than 5 % of the busiest month's orders: Oct–Nov 2016, Feb 2017.")


def test_nothing_hidden_without_sparse_edges(two_years):
    shown, hidden = trim_sparse_edges(two_years)
    assert len(shown) == len(two_years) and hidden == []
    assert hidden_months_caption(hidden) is None


def test_growth_headline_driven_by_orders(two_years):
    assert growth_headline(two_years) == (
        "Revenue up 102 % on the same months of 2017",
        "Driven by more orders (+100 %), not bigger baskets (+1 %)",
    )


def test_growth_headline_when_revenue_falls():
    monthly = monthly_trend(make_monthly_pedidos([(2017, 1, 5, 100.0), (2018, 1, 4, 100.0)]))
    assert growth_headline(monthly) == (
        "Revenue down 20 % on the same months of 2017",
        "Driven by fewer orders (-20 %), not smaller baskets (+0 %)",
    )


def test_growth_headline_when_the_ticket_moved_too():
    monthly = monthly_trend(make_monthly_pedidos([(2017, 1, 1, 100.0), (2018, 1, 2, 150.0)]))
    assert growth_headline(monthly) == (
        "Revenue up 200 % on the same months of 2017", "Orders +100 %, average ticket +50 %")


def test_busiest_month_title_without_a_previous_year():
    monthly = monthly_trend(make_monthly_pedidos([(2018, 1, 4, 100.0), (2018, 2, 3, 1_000_000.0)]))
    assert growth_headline(monthly) == ("Busiest month: February 2018, R$ 3.00M", None)


def test_monthly_figure_marks_the_busiest_month(two_years):
    figure = monthly_trend_figure(two_years, theme="dark")
    line, peak = figure.data

    assert line.line.color == "#338ced"
    assert list(peak.text) == ["Jan 2018: R$ 400"]
    assert figure.layout.title.text == "Revenue up 102 % on the same months of 2017"
    assert figure.layout.yaxis.title.text == "Revenue (R$)"


# --- T30: top sellers and categories ---


def make_catalogo(items: list[tuple[str, str | None, float]]) -> pd.DataFrame:
    return pd.DataFrame(items, columns=["seller_id", "category_en", "price"]).astype(
        {"seller_id": "string", "category_en": "string", "price": "float64"})


@pytest.fixture
def catalogo() -> pd.DataFrame:
    # Revenue 1000: seller S1 600 (2 items), S2 300, S3 100. Categories: toys 500, auto 400, unknown 100 (no category).
    return make_catalogo([("S1", "toys", 400.0), ("S1", "auto", 200.0), ("S2", "toys", 100.0),
                          ("S2", "auto", 200.0), ("S3", None, 100.0)])


def test_top_sellers_sorted_with_share_of_all_revenue(catalogo):
    sellers = top_sellers(catalogo)

    assert list(sellers.index) == ["S1", "S2", "S3"]
    assert sellers["revenue"].tolist() == pytest.approx([600.0, 300.0, 100.0])
    assert sellers["items"].tolist() == [2, 2, 1]
    assert sellers["share"].tolist() == pytest.approx([0.6, 0.3, 0.1])


def test_top_n_keeps_shares_against_the_whole_selection(catalogo):
    sellers = top_sellers(catalogo, n=2)

    assert list(sellers.index) == ["S1", "S2"]
    assert sellers["share"].sum() == pytest.approx(0.9)


def test_missing_category_is_unknown(catalogo):
    categories = top_categories(catalogo)

    assert list(categories.index) == ["toys", "auto", "unknown"]
    assert categories["revenue"].tolist() == pytest.approx([500.0, 400.0, 100.0])


def test_ranking_headlines(catalogo):
    assert top_sellers_figure(top_sellers(catalogo)).layout.title.text == "The top 3 sellers bring 100.0 % of revenue"
    assert top_sellers_figure(top_sellers(catalogo)).layout.title.subtitle.text == "The best one alone: 60.0 %"
    top_two = top_sellers_figure(top_sellers(catalogo, n=2))
    assert top_two.layout.title.text == "The top 2 sellers bring 90.0 % of revenue"
    only = top_categories_figure(top_categories(make_catalogo([("S1", "toys", 10.0)])))
    assert only.layout.title.text == "The only category in this selection brings all the revenue"


def test_figures_put_the_best_on_top_and_accent_the_first_three():
    items = [(f"S{rank:02d}", "toys", 100.0 - rank) for rank in range(12)]
    bar = top_sellers_figure(top_sellers(make_catalogo(items))).data[0]

    assert len(bar.y) == 10
    assert bar.y[0] == "S00"
    assert len(set(bar.marker.color[:3])) == 1 and bar.marker.color[3] != bar.marker.color[0]


def test_category_labels_are_readable_and_table_follows_the_bars(catalogo):
    categories = top_categories(make_catalogo([("S1", "bed_bath_table", 10.0)]))

    assert top_categories_figure(categories).data[0].y == ("bed bath table",)
    table = ranking_table(top_sellers(catalogo), "Seller")
    assert table.loc["S1"].tolist() == ["R$ 600", "60.0 %", "2"]


def test_rankings_with_zero_revenue_have_zero_shares():
    free_items = make_catalogo([("S1", "toys", 0.0), ("S2", "auto", 0.0)])

    sellers = top_sellers(free_items)

    assert sellers["share"].tolist() == [0.0, 0.0]
    assert top_sellers_figure(sellers).layout.title.text == "The top 2 sellers bring 0.0 % of revenue"


# --- T33: map of Brazil ---


@pytest.fixture
def mini_geojson() -> dict:
    square = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]}
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": code, "properties": {}, "geometry": square} for code in ("SP", "RJ", "AC")]}


def test_map_colours_only_the_selected_states_over_a_grey_base(mini_geojson):
    states = revenue_by_state(make_state_pedidos([("SP", 300.0), ("SP", 100.0), ("RJ", 100.0)]))

    base, coloured = state_map_figure(states, mini_geojson).data

    assert set(base.locations) == {"SP", "RJ", "AC"}
    assert list(coloured.locations) == ["SP", "RJ"]
    assert list(coloured.z) == pytest.approx([400.0, 100.0])


def test_map_follows_the_state_filter(mini_geojson):
    states = revenue_by_state(make_state_pedidos([("RJ", 100.0)]))

    base, coloured = state_map_figure(states, mini_geojson).data

    assert set(base.locations) == {"SP", "RJ", "AC"}
    assert list(coloured.locations) == ["RJ"]


def test_map_headline_names_the_biggest_market(mini_geojson):
    states = revenue_by_state(make_state_pedidos([("SP", 300.0), ("RJ", 100.0)]))

    title = state_map_figure(states, mini_geojson).layout.title.text
    assert title == "São Paulo is the biggest market, with 75.0 % of revenue"


# --- T38: click a state to filter ---


def test_toggle_adds_a_state_then_removes_it():
    assert toggle_state([], "SP", {"SP", "RJ"}) == ["SP"]
    assert toggle_state(["SP"], "SP", {"SP", "RJ"}) == []


def test_toggle_keeps_the_other_states():
    assert toggle_state(["SP"], "RJ", {"SP", "RJ"}) == ["RJ", "SP"]
    assert toggle_state(["RJ", "SP"], "SP", {"SP", "RJ"}) == ["RJ"]


def test_toggle_ignores_a_state_without_data():
    assert toggle_state(["SP"], "AC", {"SP", "RJ"}) == ["SP"]


def test_map_fades_the_states_outside_the_selection(mini_geojson):
    states = revenue_by_state(make_state_pedidos([("SP", 300.0), ("RJ", 100.0)]))

    unselected_map = state_map_figure(states, mini_geojson).data[1]
    selected_map = state_map_figure(states, mini_geojson, selected=["RJ"]).data[1]

    assert unselected_map.selectedpoints is None
    assert list(selected_map.selectedpoints) == [1]  # RJ is the second row, SP the biggest
    assert selected_map.unselected.marker.opacity < 1


def test_monthly_figure_with_few_months_has_a_point_and_a_tick_per_month():
    monthly = monthly_trend(make_monthly_pedidos([(2016, 9, 1, 136.23), (2016, 10, 1, 69.02)]))
    line = monthly_trend_figure(monthly).data[0]
    assert line.mode == "lines+markers"
    assert monthly_trend_figure(monthly).layout.xaxis.dtick == "M1"


def test_monthly_figure_with_a_single_month_still_draws_it():
    figure = monthly_trend_figure(monthly_trend(make_monthly_pedidos([(2016, 10, 5, 100.0)])))
    assert figure.data[0].mode == "lines+markers"
    assert figure.layout.xaxis.dtick == "M1"


def test_monthly_figure_over_many_months_is_a_plain_line_with_automatic_ticks():
    months = [(2017 + (index // 12), index % 12 + 1, 1, 100.0) for index in range(24)]
    figure = monthly_trend_figure(monthly_trend(make_monthly_pedidos(months)))
    assert figure.data[0].mode == "lines"
    assert figure.layout.xaxis.dtick is None
