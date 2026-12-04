"""Loading the 3 contract CSVs in the dashboard: clear failures instead of a traceback, mock detection, filters."""

import os

import app
import pandas as pd
import pytest
from freshness import has_new_data
from test_catalogo_productos_sql import CONTRACT_COLUMNS as CATALOGO_CONTRACT
from test_pedidos_sql import CONTRACT_COLUMNS as PEDIDOS_CONTRACT
from test_vendedores_sql import CONTRACT_COLUMNS as VENDEDORES_CONTRACT

import charts
import kpis
from delivery import delivered_orders


class Stopped(Exception):
    """Stands for st.stop(), which ends the script run."""


def one_row_pedidos() -> pd.DataFrame:
    return pd.DataFrame([{
        "order_id": "o1", "customer_unique_id": "c1", "customer_state": "SP", "purchase_date": "2018-01-02",
        "purchase_year": 2018, "purchase_month": 1, "order_status": "delivered", "payment_total": 10.0,
        "delivery_days": 5, "is_late": 0, "review_score": 5.0,
    }])


@pytest.fixture
def output_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "OUTPUT_DIR", tmp_path)
    return tmp_path


def test_contract_columns_of_the_etl_are_the_ones_the_dashboard_reads():
    dashboard_columns = {
        "pedidos": set(app.CSV_DTYPES["pedidos"]) | set(app.DATE_COLUMNS["pedidos"]),
        "vendedores": set(app.CSV_DTYPES["vendedores"]),
        "catalogo_productos": set(app.CSV_DTYPES["catalogo_productos"]),
    }

    assert dashboard_columns == {
        "pedidos": set(PEDIDOS_CONTRACT),
        "vendedores": set(VENDEDORES_CONTRACT),
        "catalogo_productos": set(CATALOGO_CONTRACT),
    }


def test_load_csv_reads_a_valid_file(output_dir):
    one_row_pedidos().to_csv(output_dir / "pedidos.csv", index=False)

    pedidos = app.load_csv("pedidos", modified_time=1.0)

    assert pedidos["order_id"].tolist() == ["o1"]
    assert str(pedidos["delivery_days"].dtype) == "Int64"


def test_load_csv_names_the_missing_column(output_dir):
    one_row_pedidos().drop(columns=["review_score"]).to_csv(output_dir / "pedidos.csv", index=False)

    with pytest.raises(ValueError, match="review_score"):
        app.load_csv("pedidos", modified_time=2.0)


def test_load_csv_rejects_a_file_that_is_not_a_table(output_dir):
    (output_dir / "pedidos.csv").write_text("order_id,customer_state\no1,SP,extra,fields\n")

    with pytest.raises(ValueError):
        app.load_csv("pedidos", modified_time=3.0)


def test_load_csv_rejects_an_empty_file(output_dir):
    (output_dir / "pedidos.csv").write_text("")

    with pytest.raises(ValueError):
        app.load_csv("pedidos", modified_time=4.0)


def test_load_datasets_stops_with_a_message_when_a_file_is_unreadable(output_dir, monkeypatch):
    for name in app.CSV_DTYPES:
        (output_dir / f"{name}.csv").write_text("not,the,right\n1,2,3\n")
    shown = []
    monkeypatch.setattr(app, "show_unreadable_csv", lambda name, error: shown.append((name, str(error))))

    def stop():
        raise Stopped

    monkeypatch.setattr(app.st, "stop", stop)

    with pytest.raises(Stopped):
        app.load_datasets()

    assert len(shown) == 1  # stopped at the first bad file
    assert shown[0][0] == "pedidos"
    assert "purchase_date" in shown[0][1]  # the message names the column that is missing


def mock_datasets(pedidos_mock: bool, vendedores_mock: bool, catalogo_mock: bool) -> dict[str, pd.DataFrame]:
    def ids(mock: bool) -> pd.Series:
        return pd.Series(["mock-1" if mock else "real-1"], dtype="string")

    return {
        "pedidos": pd.DataFrame({"order_id": ids(pedidos_mock)}),
        "vendedores": pd.DataFrame({"seller_id": ids(vendedores_mock)}),
        "catalogo_productos": pd.DataFrame({"order_id": ids(catalogo_mock)}),
    }


@pytest.mark.parametrize("flags, expected", [
    ((False, False, False), False),
    ((True, True, True), True),
    ((False, True, False), True),   # real pedidos next to mock vendedores: still not real data
    ((False, False, True), True),
])
def test_is_mock_data_checks_the_3_files(flags, expected):
    assert app.is_mock_data(mock_datasets(*flags)) is expected


def test_orders_without_year_or_state_are_counted_only_when_a_filter_drops_them():
    pedidos = pd.DataFrame({
        "purchase_year": pd.array([2017, None, 2018, 2018], dtype="Int64"),
        "customer_state": pd.array(["SP", "SP", None, "RJ"], dtype="string"),
    })

    assert app.count_unplaced_orders(pedidos, app.Filters(years=[], states=[])) == 0
    assert app.count_unplaced_orders(pedidos, app.Filters(years=[2018], states=[])) == 1
    assert app.count_unplaced_orders(pedidos, app.Filters(years=[], states=["SP"])) == 1
    assert app.count_unplaced_orders(pedidos, app.Filters(years=[2018], states=["SP"])) == 2


def test_one_format_count_for_the_whole_dashboard_and_it_guards_missing_values():
    assert charts.format_count is kpis.format_count
    assert kpis.format_count(pd.NA) == kpis.MISSING_VALUE
    assert kpis.format_count(1234) == "1,234"


def test_delivered_orders_refuses_an_is_late_value_other_than_0_and_1():
    pedidos = pd.DataFrame({
        "is_late": pd.array([0, 1, 2], dtype="Int64"),
        "delivery_days": pd.array([3, 4, 5], dtype="Int64"),
    })

    with pytest.raises(ValueError, match="is_late must be 0 or 1, found \\[2\\]"):
        delivered_orders(pedidos)


def test_load_csv_turns_a_decimal_in_an_integer_column_into_a_value_error(output_dir):
    # pandas raises a TypeError here, not a ValueError: it must not reach the browser as a traceback
    one_row_pedidos().assign(delivery_days=5.5).to_csv(output_dir / "pedidos.csv", index=False)

    with pytest.raises(ValueError, match="does not fit its column type"):
        app.load_csv("pedidos", modified_time=5.0)


# --- #168/#180: the latest files win, and the page records which ones it showed ---


def write_valid_csvs(output_dir, order_id: str) -> None:
    pedidos = one_row_pedidos().assign(order_id=order_id)
    pedidos.to_csv(output_dir / "pedidos.csv", index=False)
    pd.DataFrame([{"seller_id": "s1", "seller_state": "SP", "n_orders": 1, "n_items": 1, "revenue": 10.0,
                   "avg_review_score": 5.0}]).to_csv(output_dir / "vendedores.csv", index=False)
    pd.DataFrame([{"order_id": order_id, "order_item_id": 1, "category_en": "toys", "seller_id": "s1", "price": 10.0,
                   "freight_value": 1.0, "purchase_year": 2018, "customer_state": "SP"}]).to_csv(
        output_dir / "catalogo_productos.csv", index=False)


def test_load_datasets_records_the_versions_it_showed(output_dir, monkeypatch):
    monkeypatch.setattr(app.st, "session_state", {})
    write_valid_csvs(output_dir, "o1")

    app.load_datasets()

    assert app.st.session_state[app.SHOWN_VERSIONS_KEY] == app.csv_versions()
    assert set(app.csv_versions()) == set(app.CSV_DTYPES)


def test_a_rewritten_file_is_read_again_and_flagged_as_new_data(output_dir, monkeypatch):
    monkeypatch.setattr(app.st, "session_state", {})
    write_valid_csvs(output_dir, "o1")
    first = app.load_datasets()
    shown = app.st.session_state[app.SHOWN_VERSIONS_KEY]

    write_valid_csvs(output_dir, "o2")
    os.utime(output_dir / "pedidos.csv", (shown["pedidos"] + 10, shown["pedidos"] + 10))
    assert has_new_data(shown, app.csv_versions())  # what the banner checks, before any rerun

    second = app.load_datasets()  # a rerun of the page: the latest file wins, no cache to clear
    assert first["pedidos"]["order_id"].tolist() == ["o1"]
    assert second["pedidos"]["order_id"].tolist() == ["o2"]
    assert not has_new_data(app.st.session_state[app.SHOWN_VERSIONS_KEY], app.csv_versions())


# --- #169: reset button, active filters line, filters in the URL ---


def test_describe_filters_names_the_active_filters():
    assert app.describe_filters(app.Filters(years=[], states=[])) == "Filters: all years · all states"
    assert app.describe_filters(app.Filters(years=[2017, 2018], states=["RJ", "SP"])) == "Filters: 2017, 2018 · RJ, SP"
    assert app.describe_filters(app.Filters(years=[2017], states=[])) == "Filters: 2017 · all states"


def test_reset_filters_empties_both_selections(monkeypatch):
    monkeypatch.setattr(app.st, "session_state", {app.YEAR_FILTER_KEY: [2017], app.STATE_FILTER_KEY: ["SP"]})

    app.reset_filters()

    assert app.st.session_state == {app.YEAR_FILTER_KEY: [], app.STATE_FILTER_KEY: []}


def test_the_filter_keys_are_the_url_parameters_of_the_issue():
    assert (app.YEAR_FILTER_KEY, app.STATE_FILTER_KEY) == ("year", "state")  # ?year=2017&state=SP
