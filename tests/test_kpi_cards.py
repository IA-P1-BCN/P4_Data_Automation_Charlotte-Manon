"""T37: monthly trend, like-for-like delta against the previous year, and the headline sentence."""

import pandas as pd
import pytest

from kpis import (
    REQUIRED_DEFINITIONS,
    YearComparison,
    change_against_previous_year,
    comparison_note,
    customer_and_service_kpis,
    headline,
    month_names,
    required_kpis,
    year_comparison,
)

DTYPES = {
    "customer_unique_id": "string",
    "payment_total": "float64",
    "delivery_days": "Int64",
    "is_late": "Int64",
    "review_score": "float64",
    "purchase_year": "Int64",
    "purchase_month": "Int64",
}


def month_rows(year: int, month: int, orders: int, payment: float, late: int = 0) -> list[dict]:
    """`orders` delivered orders in one month, each a different customer; the first `late` ones are late."""
    return [
        {"customer_unique_id": f"{year}-{month}-{i}", "payment_total": payment, "delivery_days": 10,
         "is_late": int(i < late), "review_score": 4.0, "purchase_year": year, "purchase_month": month}
        for i in range(orders)
    ]


def make_pedidos(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=list(DTYPES)).astype(DTYPES)


def months(year: int, month_list: range, orders: int, payment: float, late: int = 0) -> list[dict]:
    return [row for month in month_list for row in month_rows(year, month, orders, payment, late)]


@pytest.fixture
def two_years() -> pd.DataFrame:
    # 2017: Jan-Aug, 10 orders a month at 100, 1 late a month. 2018: Jan-Aug, 12 orders a month at 100, 2 late.
    return make_pedidos(months(2017, range(1, 9), 10, 100.0, late=1) + months(2018, range(1, 9), 12, 100.0, late=2))


def by_label(kpis):
    return {kpi.label: kpi for kpi in kpis}


# --- trend --------------------------------------------------------------------------------------------


def test_trend_has_one_value_per_month(two_years):
    kpis = by_label(required_kpis(two_years, with_trend=True))

    assert kpis["Total revenue"].trend == (1000.0,) * 8 + (1200.0,) * 8
    assert kpis["Orders"].trend == (10,) * 8 + (12,) * 8


def test_trend_is_hidden_under_3_months():
    pedidos = make_pedidos(months(2017, range(1, 3), 10, 100.0))

    assert by_label(required_kpis(pedidos, with_trend=True))["Orders"].trend is None


def test_trend_drops_the_sparse_edge_months():
    # Sep 2016 has 1 order against 100 in the busiest month: below 5 %, so it is not part of the trend.
    pedidos = make_pedidos(month_rows(2016, 9, 1, 100.0) + months(2016, range(10, 13), 100, 100.0))

    assert by_label(required_kpis(pedidos, with_trend=True))["Orders"].trend == (100, 100, 100)


def test_repeat_customers_has_no_monthly_trend(two_years):
    kpis = by_label(customer_and_service_kpis(two_years, with_trend=True))

    assert kpis["Repeat customers"].trend is None
    assert kpis["Unique customers"].trend is not None


def test_trend_is_not_computed_by_default(two_years):
    assert all(kpi.trend is None for kpi in required_kpis(two_years))


# --- delta against the previous year --------------------------------------------------------------------


def test_delta_compares_the_months_both_years_have(two_years):
    comparison = year_comparison(two_years, [2018])

    kpis = by_label(required_kpis(two_years[two_years["purchase_year"] == 2018], comparison))

    assert comparison.months == tuple(range(1, 9))
    assert kpis["Orders"].delta == "+20.0 %"            # 12 vs 10 orders a month
    assert kpis["Total revenue"].delta == "+20.0 %"
    assert kpis["Average ticket"].delta == "+0.0 %"


def test_delta_only_covers_the_shared_months():
    # 2018 has 12 months, 2017 only 6: the delta compares Jan-Jun, not 12 against 6 months.
    pedidos = make_pedidos(months(2017, range(1, 7), 10, 100.0) + months(2018, range(1, 13), 10, 100.0))

    comparison = year_comparison(pedidos, [2018])

    assert comparison.months == tuple(range(1, 7))
    assert by_label(required_kpis(pedidos[pedidos["purchase_year"] == 2018], comparison))["Orders"].delta == "+0.0 %"


def test_share_kpis_show_a_change_in_points(two_years):
    comparison = year_comparison(two_years, [2018])

    late = by_label(required_kpis(two_years[two_years["purchase_year"] == 2018], comparison))["Late deliveries"]

    assert late.delta == "+6.7 pts"                     # 2/12 late against 1/10
    assert late.delta_color == "inverse"


def test_delta_colour_is_normal_for_good_when_up(two_years):
    comparison = year_comparison(two_years, [2018])

    kpis = by_label(required_kpis(two_years[two_years["purchase_year"] == 2018], comparison))

    assert kpis["Orders"].delta_color == "normal"
    assert by_label(customer_and_service_kpis(two_years, comparison))["Average delivery time"].delta_color == "inverse"


def test_delta_help_names_the_months(two_years):
    comparison = year_comparison(two_years, [2018])

    orders = by_label(required_kpis(two_years[two_years["purchase_year"] == 2018], comparison))["Orders"]

    assert "2017" in orders.help and "Jan–Aug" in orders.help


@pytest.mark.parametrize("years", [[], [2017, 2018], [2017]])
def test_no_comparison_without_exactly_one_year_and_a_previous_year(two_years, years):
    assert year_comparison(two_years, years) is None


def test_no_comparison_when_the_previous_year_is_too_thin():
    # 2016 only has 2 usable months: a delta on 2 months would be noise.
    pedidos = make_pedidos(months(2016, range(10, 12), 100, 100.0) + months(2017, range(1, 13), 100, 100.0))

    assert year_comparison(pedidos, [2017]) is None


def test_no_delta_without_comparison(two_years):
    assert all(kpi.delta is None for kpi in required_kpis(two_years))


def test_no_delta_when_the_previous_value_is_zero_or_missing():
    # No payments at all in 2017: a change against 0 is undefined, never infinity.
    pedidos = make_pedidos(months(2017, range(1, 5), 10, 0.0) + months(2018, range(1, 5), 10, 100.0))

    kpis = by_label(required_kpis(pedidos[pedidos["purchase_year"] == 2018], year_comparison(pedidos, [2018])))

    assert kpis["Total revenue"].delta is None
    assert kpis["Orders"].delta == "+0.0 %"


# --- headline ---------------------------------------------------------------------------------------------


def test_headline_without_comparison(two_years):
    # 8 x 10 + 8 x 12 = 176 orders, 17.6k revenue, 8 + 16 = 24 late over 176 delivered = 13.6 %
    assert headline(two_years) == "R$ 17,600 of revenue from 176 orders, and 13.6 % of delivered orders arrive late."


def test_headline_with_a_year_comparison(two_years):
    current = two_years[two_years["purchase_year"] == 2018]

    assert headline(current, year_comparison(two_years, [2018])) == (
        "Revenue is up 20.0 % on 2017 over the same months, and 16.7 % of delivered orders arrive late."
    )


def test_headline_says_down_for_a_drop():
    pedidos = make_pedidos(months(2017, range(1, 6), 20, 100.0) + months(2018, range(1, 6), 10, 100.0))

    sentence = headline(pedidos[pedidos["purchase_year"] == 2018], year_comparison(pedidos, [2018]))

    assert sentence.startswith("Revenue is down 50.0 % on 2017")


def test_headline_is_hidden_when_there_is_too_little_data():
    assert headline(make_pedidos(month_rows(2018, 1, 5, 100.0))) is None
    assert headline(make_pedidos([])) is None


def test_headline_is_hidden_without_a_late_share():
    # Orders but none delivered: the late share is undefined, so the sentence would be half empty.
    rows = month_rows(2018, 1, 40, 100.0)
    pedidos = make_pedidos(rows).assign(is_late=pd.array([pd.NA] * 40, dtype="Int64"))

    assert headline(pedidos) is None


# --- what the changes are computed on -----------------------------------------------------------------


def test_comparison_note_names_the_years_and_the_months(two_years):
    note = comparison_note(year_comparison(two_years, [2018]))

    assert "2018 with 2017" in note and "Jan–Aug" in note


def test_no_comparison_note_without_a_comparison():
    assert comparison_note(None) is None


@pytest.mark.parametrize(("months", "expected"), [
    ((1, 2, 3), "Jan–Mar"),
    ((1, 3, 4), "Jan, Mar, Apr"),
    ((2, 4, 6, 8), "Feb, Apr, Jun, Aug"),
])
def test_month_names_ranges_and_lists(months, expected):
    assert month_names(months) == expected


# --- missing figures ---------------------------------------------------------------------------------------

LATE_SHARE = REQUIRED_DEFINITIONS[3]


@pytest.mark.parametrize("missing_side", ["current", "reference"])
def test_no_change_when_a_share_is_missing_on_one_side(missing_side):
    # Orders but none delivered: the late share is undefined, so there is no change to show.
    ok = make_pedidos(month_rows(2018, 1, 10, 100.0, late=1))
    undefined = ok.assign(is_late=pd.array([pd.NA] * len(ok), dtype="Int64"))
    sides = {"current": ok, "reference": ok} | {missing_side: undefined}

    comparison = YearComparison(year=2018, previous_year=2017, months=(1, 2, 3), **sides)

    assert change_against_previous_year(LATE_SHARE, comparison) is None


# --- the cards on the page ----------------------------------------------------------------------------------


def test_cards_render_with_and_without_trend_and_delta():
    from streamlit.testing.v1 import AppTest

    def script():
        from app import render_kpi_row

        from kpis import Kpi

        render_kpi_row([
            Kpi("Orders", "12", "help", trend=(1.0, 2.0, 3.0), delta="+20.0 %"),
            Kpi("Late deliveries", "6.7 %", "help", delta="+1.0 pts", delta_color="inverse"),
            Kpi("Plain", "1", "help"),
        ])

    app = AppTest.from_function(script).run()

    assert not app.exception
    assert [(metric.label, metric.value, metric.delta) for metric in app.metric] == [
        ("Orders", "12", "+20.0 %"), ("Late deliveries", "6.7 %", "+1.0 pts"), ("Plain", "1", ""),
    ]
