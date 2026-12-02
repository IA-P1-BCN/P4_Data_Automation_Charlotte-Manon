import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from src.config import get_db_url
from src.olist_ETL import build_datasets, extract, transform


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
