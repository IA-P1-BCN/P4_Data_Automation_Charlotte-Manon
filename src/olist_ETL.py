import math
from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

QUERIES_DIR = Path(__file__).parent.parent / "queries"
DATASETS = ["pedidos", "vendedores", "catalogo_productos"]


def extract(name: str, engine: Engine, queries_dir: Path = QUERIES_DIR) -> pd.DataFrame:
    """Run queries/<name>.sql and return the result as a DataFrame."""
    sql = (queries_dir / f"{name}.sql").read_text()
    return pd.read_sql(text(sql), engine)


def transform(name: str, df: pd.DataFrame) -> pd.DataFrame:
    """Light cleaning (dates, types). Returns a new DataFrame, the input is untouched."""
    df = df.copy()
    if name == "pedidos":
        df["purchase_date"] = pd.to_datetime(df["purchase_date"])
        # Int64 (capital I) keeps NULLs; plain int would fail and float would turn 1 into 1.0
        df["delivery_days"] = df["delivery_days"].astype("Int64")
        df["is_late"] = df["is_late"].astype("Int64")
    return df


def build_datasets(engine: Engine) -> dict[str, pd.DataFrame]:
    """One clean DataFrame per dataset: {"pedidos": df, ...}."""
    return {name: transform(name, extract(name, engine)) for name in DATASETS}


class GrainValidationError(ValueError):
    """A dataset breaks its grain: the ETL must stop before writing any CSV."""


def _check_unique(datasets: dict[str, pd.DataFrame], name: str, key: list[str]) -> None:
    n_dup = int(datasets[name].duplicated(subset=key).sum())
    if n_dup:
        raise GrainValidationError(
            f"{name}: ({', '.join(key)}) is not unique, {n_dup} duplicate row(s)"
        )


def _check_revenue(datasets: dict[str, pd.DataFrame], engine: Engine) -> None:
    got = float(datasets["pedidos"]["payment_total"].sum())
    with engine.connect() as conn:
        expected = conn.execute(text("SELECT SUM(payment_value) FROM order_payments")).scalar()
    if expected is None:  # SUM of an empty table is NULL
        raise GrainValidationError("revenue: order_payments is empty, nothing to check against")
    expected = float(expected)
    if not math.isclose(got, expected, abs_tol=0.01):  # 1 cent: float sums are never exact
        raise GrainValidationError(
            f"revenue: SUM(payment_total) in pedidos is {got:.2f}, "
            f"SUM(payment_value) in order_payments is {expected:.2f} "
            f"(difference {got - expected:+.2f})"
        )


def validate_grain(datasets: dict[str, pd.DataFrame], engine: Engine) -> None:
    """Raise GrainValidationError if a dataset breaks its grain (README section 7)."""
    _check_unique(datasets, "pedidos", ["order_id"])
    _check_unique(datasets, "vendedores", ["seller_id"])
    _check_unique(datasets, "catalogo_productos", ["order_id", "order_item_id"])
    _check_revenue(datasets, engine)
