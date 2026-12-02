"""KPI values on a small fixed pedidos sample, checked by hand against README section 6."""

import pandas as pd
import pytest

from kpis import MISSING_VALUE, customer_and_service_kpis, required_kpis, seller_kpis

# Same nullable dtypes as the dashboard's CSV loading (dashboard/app.py, CSV_DTYPES).
PEDIDOS_DTYPES = {
    "customer_unique_id": "string",
    "payment_total": "float64",
    "delivery_days": "Int64",
    "is_late": "Int64",
    "review_score": "float64",
}


def make_pedidos(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=list(PEDIDOS_DTYPES)).astype(PEDIDOS_DTYPES)


@pytest.fixture
def pedidos() -> pd.DataFrame:
    # Customer A orders twice; order 3 is not delivered and has no review.
    return make_pedidos([
        {"customer_unique_id": "A", "payment_total": 100.00, "delivery_days": 10, "is_late": 0, "review_score": 5.0},
        {"customer_unique_id": "A", "payment_total": 200.25, "delivery_days": 20, "is_late": 1, "review_score": 3.0},
        {"customer_unique_id": "B", "payment_total": 50.00, "delivery_days": pd.NA, "is_late": pd.NA,
         "review_score": None},
        {"customer_unique_id": "C", "payment_total": 1000.00, "delivery_days": 6, "is_late": 0, "review_score": 4.0},
    ])


def values_by_label(kpis) -> dict[str, str]:
    return {kpi.label: kpi.value for kpi in kpis}


def test_required_kpis(pedidos):
    assert values_by_label(required_kpis(pedidos)) == {
        "Total revenue": "R$ 1,350",        # 100 + 200.25 + 50 + 1000
        "Orders": "4",
        "Average ticket": "R$ 337.56",      # 1350.25 / 4
        "Late deliveries": "33.3 %",        # 1 late / 3 delivered: the undelivered order is ignored
    }


def test_customer_and_service_kpis(pedidos):
    assert values_by_label(customer_and_service_kpis(pedidos)) == {
        "Average delivery time": "12.0 days",   # (10 + 20 + 6) / 3 delivered
        "Average review score": "4.00 / 5",     # (5 + 3 + 4) / 3 reviewed
        "Unique customers": "3",
        "Repeat customers": "33.3 %",           # only A has 2+ orders
    }


def test_empty_selection_shows_missing_value_for_undefined_ratios():
    empty = make_pedidos([])

    assert values_by_label(required_kpis(empty)) == {
        "Total revenue": "R$ 0",
        "Orders": "0",
        "Average ticket": MISSING_VALUE,
        "Late deliveries": MISSING_VALUE,
    }
    assert values_by_label(customer_and_service_kpis(empty)) == {
        "Average delivery time": MISSING_VALUE,
        "Average review score": MISSING_VALUE,
        "Unique customers": "0",
        "Repeat customers": MISSING_VALUE,
    }


def test_seller_kpis():
    # 10 sellers at 100 and 2 at 50: total 1100, average 91.67, the 10 best bring 1000.
    vendedores = pd.DataFrame({"revenue": [100.0] * 10 + [50.0] * 2})

    active, average, share = seller_kpis(vendedores)

    assert active.value == "12"
    assert average.value == "R$ 92"
    assert share.value == "90.9 %"
