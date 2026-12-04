import re

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from src.config import get_db_url
from src.olist_ETL import (
    CONTRACT_COLUMNS,
    GrainValidationError,
    build_datasets,
    extract,
    transform,
    validate_grain,
)


def test_extract_reads_the_sql_file_and_returns_a_dataframe(tmp_path):
    (tmp_path / "demo.sql").write_text("SELECT 1 AS a, 'x' AS b")
    engine = create_engine("sqlite://")  # in-memory DB: no MySQL needed

    df = extract("demo", engine, queries_dir=tmp_path)

    assert list(df.columns) == ["a", "b"]
    assert len(df) == 1


def test_extract_unknown_query_name_raises_and_names_the_path(tmp_path):
    engine = create_engine("sqlite://")

    with pytest.raises(FileNotFoundError, match="nope.sql"):
        extract("nope", engine, queries_dir=tmp_path)


def test_transform_pedidos_casts_dates_and_nullable_ints():
    raw = pd.DataFrame({
        "purchase_date": ["2017-10-02", "2018-01-05"],
        "delivery_days": [8.0, None],  # NULL makes pandas use float
        "is_late": [0.0, None],
    })

    out = transform("pedidos", raw)

    assert pd.api.types.is_datetime64_any_dtype(out["purchase_date"])
    assert str(out["delivery_days"].dtype) == "Int64"
    assert str(out["is_late"].dtype) == "Int64"
    assert out["is_late"].isna().tolist() == [False, True]  # NULL stays NULL


def test_transform_does_not_modify_its_input():
    raw = pd.DataFrame({"purchase_date": ["2017-10-02"], "delivery_days": [1.0], "is_late": [0.0]})
    transform("pedidos", raw)
    assert raw["purchase_date"].iloc[0] == "2017-10-02"


def test_transform_other_datasets_are_returned_unchanged():
    raw = pd.DataFrame({"seller_id": ["s1"], "n_orders": [3]})
    pd.testing.assert_frame_equal(transform("vendedores", raw), raw)


@pytest.fixture(scope="module")
def engine():
    try:
        eng = create_engine(get_db_url())
        with eng.connect() as conn:
            conn.execute(text("SELECT 1 FROM orders LIMIT 1"))
    except Exception as exc:
        pytest.skip(f"MySQL with the Olist tables is not available: {exc}")
    return eng


def test_build_datasets_works_with_the_3_queries(engine):
    datasets = build_datasets(engine)

    assert set(datasets) == {"pedidos", "vendedores", "catalogo_productos"}
    assert all(len(df) > 0 for df in datasets.values())


def _frame(name, **values):
    """A dataset with every contract column (None) and the given columns filled."""
    n = len(next(iter(values.values())))
    df = pd.DataFrame({col: [None] * n for col in CONTRACT_COLUMNS[name]})
    for col, data in values.items():
        df[col] = data
    return df


def _valid_datasets():
    """Tiny datasets that respect the grain of each table; every price sums to 30.0."""
    return {
        "pedidos": _frame("pedidos", order_id=["o1", "o2"], payment_total=[10.0, 20.0]),
        "vendedores": _frame("vendedores", seller_id=["s1", "s2"], revenue=[10.0, 20.0]),
        "catalogo_productos": _frame(
            "catalogo_productos",
            order_id=["o1", "o1", "o2"],
            order_item_id=[1, 2, 1],
            price=[5.0, 5.0, 20.0],
        ),
    }


@pytest.fixture
def payments_engine():
    """In-memory DB: order_payments and order_items both sum to 30.0 (as in _valid_datasets)."""
    eng = create_engine("sqlite://")
    with eng.begin() as conn:
        conn.execute(text("CREATE TABLE order_payments (order_id TEXT, payment_value REAL)"))
        conn.execute(text("INSERT INTO order_payments VALUES ('o1', 4), ('o1', 6), ('o2', 20)"))
        conn.execute(text("CREATE TABLE order_items (order_id TEXT, price REAL)"))
        conn.execute(text("INSERT INTO order_items VALUES ('o1', 5), ('o1', 5), ('o2', 20)"))
    return eng


def test_validate_grain_passes_on_valid_datasets(payments_engine):
    validate_grain(_valid_datasets(), payments_engine)  # must not raise


def test_validate_grain_fails_on_duplicated_order_id_in_pedidos(payments_engine):
    datasets = _valid_datasets()
    # a join that repeats an order: o1 appears twice
    datasets["pedidos"] = pd.concat([datasets["pedidos"], datasets["pedidos"].iloc[[0]]])

    with pytest.raises(GrainValidationError, match=r"pedidos.*order_id.*1 duplicate"):
        validate_grain(datasets, payments_engine)


def test_validate_grain_fails_on_duplicated_seller_id_in_vendedores(payments_engine):
    datasets = _valid_datasets()
    datasets["vendedores"] = pd.concat([datasets["vendedores"], datasets["vendedores"]])

    with pytest.raises(GrainValidationError, match=r"vendedores.*seller_id.*2 duplicate"):
        validate_grain(datasets, payments_engine)


def test_validate_grain_fails_on_duplicated_item_in_catalogo(payments_engine):
    datasets = _valid_datasets()
    # same (order_id, order_item_id) twice: a join repeated the item
    datasets["catalogo_productos"] = pd.concat(
        [datasets["catalogo_productos"], datasets["catalogo_productos"].iloc[[0]]]
    )

    with pytest.raises(
        GrainValidationError, match=r"catalogo_productos.*order_id, order_item_id.*1 duplicate"
    ):
        validate_grain(datasets, payments_engine)


def test_validate_grain_fails_when_revenue_differs_from_payments(payments_engine):
    datasets = _valid_datasets()
    datasets["pedidos"].loc[0, "payment_total"] = 15.0  # 35 instead of 30

    expected = (
        "revenue: SUM(payment_total) in pedidos is 35.00, "
        "SUM(payment_value) in order_payments is 30.00 (difference +5.00)"
    )
    with pytest.raises(GrainValidationError, match=re.escape(expected)):
        validate_grain(datasets, payments_engine)


def test_validate_grain_fails_clearly_when_order_payments_is_empty():
    eng = create_engine("sqlite://")
    with eng.begin() as conn:
        conn.execute(text("CREATE TABLE order_payments (order_id TEXT, payment_value REAL)"))

    with pytest.raises(GrainValidationError, match="order_payments is empty"):
        validate_grain(_valid_datasets(), eng)


def test_validate_grain_fails_on_an_empty_dataset(payments_engine):
    datasets = _valid_datasets()
    datasets["vendedores"] = datasets["vendedores"].iloc[0:0]

    with pytest.raises(GrainValidationError, match=r"vendedores: no rows"):
        validate_grain(datasets, payments_engine)


def test_validate_grain_fails_on_a_renamed_column(payments_engine):
    datasets = _valid_datasets()
    datasets["catalogo_productos"] = datasets["catalogo_productos"].rename(
        columns={"category_en": "category"}
    )

    with pytest.raises(GrainValidationError, match=r"catalogo_productos: columns .*category_en"):
        validate_grain(datasets, payments_engine)


def test_validate_grain_fails_when_catalogo_price_differs_from_order_items(payments_engine):
    datasets = _valid_datasets()
    datasets["catalogo_productos"].loc[2, "price"] = 15.0  # an item lost by a join: 25 instead of 30

    expected = (
        "revenue: SUM(price) in catalogo_productos is 25.00, "
        "SUM(price) in order_items is 30.00 (difference -5.00)"
    )
    with pytest.raises(GrainValidationError, match=re.escape(expected)):
        validate_grain(datasets, payments_engine)


def test_validate_grain_fails_when_vendedores_revenue_differs_from_order_items(payments_engine):
    datasets = _valid_datasets()
    datasets["vendedores"].loc[1, "revenue"] = 25.0  # 35 instead of 30

    with pytest.raises(GrainValidationError, match=r"SUM\(revenue\) in vendedores is 35.00"):
        validate_grain(datasets, payments_engine)


def test_validate_grain_allows_a_few_orders_without_payment(payments_engine):
    datasets = _valid_datasets()
    n = 200
    datasets["pedidos"] = _frame(
        "pedidos",
        order_id=[f"o{i}" for i in range(n)],
        payment_total=[30.0] + [None] * 1 + [0.0] * (n - 2),  # 1 NULL in 200 = 0.5%, under the limit
    )
    validate_grain(datasets, payments_engine)  # must not raise


def test_validate_grain_fails_when_too_many_orders_have_no_payment(payments_engine):
    datasets = _valid_datasets()
    datasets["pedidos"].loc[1, "payment_total"] = None  # 1 NULL in 2 = 50%: a load without payments

    with pytest.raises(GrainValidationError, match=r"payment_total: 1 of 2 orders \(50.0%\) have no payment"):
        validate_grain(datasets, payments_engine)


def test_revenue_check_compares_cents_so_float_noise_never_fails(payments_engine):
    datasets = _valid_datasets()
    # 3000 amounts of 0.01 add up to 30.000000000000004 in float: still exactly 30.00
    n = 3000
    datasets["pedidos"] = _frame(
        "pedidos", order_id=[f"o{i}" for i in range(n)], payment_total=[0.01] * n
    )
    with payments_engine.begin() as conn:
        conn.execute(text("DELETE FROM order_payments"))
        conn.execute(text("INSERT INTO order_payments VALUES ('x', 30.0)"))

    validate_grain(datasets, payments_engine)  # must not raise


def test_a_duplicated_join_makes_validate_grain_fail():
    """The grain trap: joining payments without aggregating repeats the order."""
    eng = create_engine("sqlite://")
    with eng.begin() as conn:
        conn.execute(text("CREATE TABLE orders (order_id TEXT)"))
        conn.execute(text("CREATE TABLE order_payments (order_id TEXT, payment_value REAL)"))
        conn.execute(text("INSERT INTO orders VALUES ('o1'), ('o2')"))
        # o1 is paid in 2 installments
        conn.execute(text("INSERT INTO order_payments VALUES ('o1', 4), ('o1', 6), ('o2', 20)"))
    bad_join = pd.read_sql(
        text(
            "SELECT o.order_id, p.payment_value AS payment_total "
            "FROM orders o JOIN order_payments p ON p.order_id = o.order_id"
        ),
        eng,
    )  # 3 rows for 2 orders: o1 is repeated
    datasets = {
        **_valid_datasets(),
        "pedidos": _frame("pedidos", order_id=bad_join["order_id"], payment_total=bad_join["payment_total"]),
    }

    with pytest.raises(GrainValidationError):
        validate_grain(datasets, eng)


def test_validate_grain_passes_on_the_real_olist_database(engine):
    validate_grain(build_datasets(engine), engine)  # skipped without MySQL


def test_revenue_check_rounds_each_amount_to_the_cent_on_both_sides(payments_engine):
    datasets = _valid_datasets()
    # 3 sub-cent amounts: each rounds to 0 cents, but their float sum (0.012) would round to 1 cent
    datasets["pedidos"] = _frame("pedidos", order_id=["a", "b", "c"], payment_total=[0.004] * 3)
    with payments_engine.begin() as conn:
        conn.execute(text("DELETE FROM order_payments"))
        conn.execute(text("INSERT INTO order_payments VALUES ('a', 0.004), ('b', 0.004), ('c', 0.004)"))

    validate_grain(datasets, payments_engine)  # must not raise
