"""State summary table and CSV export on a small fixed pedidos sample, checked by hand."""

import io

import pandas as pd
import pytest

from tables import state_summary, to_csv_bytes


@pytest.fixture
def pedidos() -> pd.DataFrame:
    # SP: 2 orders (100 late-free delivered in 10 days, 300 late delivered in 20 days). RJ: 1 order of 50, undelivered.
    return pd.DataFrame({
        "customer_state": ["SP", "SP", "RJ"],
        "payment_total": [100.0, 300.0, 50.0],
        "is_late": pd.array([0, 1, pd.NA], dtype="Int64"),
        "delivery_days": pd.array([10, 20, pd.NA], dtype="Int64"),
        "review_score": [5.0, 3.0, None],
    })


def test_one_row_per_state_highest_revenue_first(pedidos):
    summary = state_summary(pedidos)

    assert summary["State"].tolist() == ["SP", "RJ"]
    assert summary["Orders"].tolist() == [2, 1]
    assert summary["Revenue (R$)"].tolist() == pytest.approx([400.0, 50.0])
    assert summary["Average ticket (R$)"].tolist() == pytest.approx([200.0, 50.0])


def test_service_columns_ignore_missing_values(pedidos):
    summary = state_summary(pedidos).set_index("State")

    assert summary.loc["SP", "Late deliveries (%)"] == pytest.approx(50.0)
    assert summary.loc["SP", "Avg delivery (days)"] == pytest.approx(15.0)
    assert summary.loc["SP", "Avg review (/5)"] == pytest.approx(4.0)
    assert pd.isna(summary.loc["RJ", "Avg delivery (days)"])
    assert pd.isna(summary.loc["RJ", "Avg review (/5)"])


def test_revenue_adds_up_to_the_filtered_orders(pedidos):
    assert state_summary(pedidos)["Revenue (R$)"].sum() == pytest.approx(pedidos["payment_total"].sum())


def test_csv_export_round_trips_without_index(pedidos):
    summary = state_summary(pedidos)

    exported = pd.read_csv(io.BytesIO(to_csv_bytes(summary)))

    assert list(exported.columns) == list(summary.columns)
    assert exported["State"].tolist() == ["SP", "RJ"]
    assert exported["Revenue (R$)"].tolist() == pytest.approx([400.0, 50.0])
