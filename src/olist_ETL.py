from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

QUERIES_DIR = Path(__file__).parent.parent / "queries"
DATASETS = ["pedidos", "vendedores", "catalogo_productos"]

# The CSV contract (README section 5): column names and order of each file
CONTRACT_COLUMNS = {
    "pedidos": [
        "order_id", "customer_unique_id", "customer_state", "purchase_date", "purchase_year",
        "purchase_month", "order_status", "payment_total", "delivery_days", "is_late",
        "review_score",
    ],
    "vendedores": ["seller_id", "seller_state", "n_orders", "n_items", "revenue", "avg_review_score"],
    "catalogo_productos": [
        "order_id", "order_item_id", "category_en", "seller_id", "price", "freight_value",
        "purchase_year", "customer_state",
    ],
}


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


def _check_not_empty(datasets: dict[str, pd.DataFrame]) -> None:
    for name, df in datasets.items():
        if df.empty:
            raise GrainValidationError(f"{name}: no rows, the query returned nothing")


def _check_columns(datasets: dict[str, pd.DataFrame]) -> None:
    for name, df in datasets.items():
        if list(df.columns) != CONTRACT_COLUMNS[name]:
            raise GrainValidationError(
                f"{name}: columns {list(df.columns)} do not match the contract "
                f"{CONTRACT_COLUMNS[name]} (README section 5)"
            )


# An order with no payment row has payment_total NULL. Olist has 1 in 99,441 (0.001%), so a share above
# 1% means the payments were not loaded.
MAX_UNPAID_SHARE = 0.01


def _check_unpaid_share(datasets: dict[str, pd.DataFrame]) -> None:
    pedidos = datasets["pedidos"]
    unpaid = int(pedidos["payment_total"].isna().sum())
    if unpaid / len(pedidos) > MAX_UNPAID_SHARE:
        raise GrainValidationError(
            f"payment_total: {unpaid} of {len(pedidos)} orders ({unpaid / len(pedidos):.1%}) have no payment, "
            f"more than {MAX_UNPAID_SHARE:.0%}: was order_payments loaded?"
        )


def _check_revenue(
    datasets: dict[str, pd.DataFrame], engine: Engine, name: str, column: str, source: str, source_column: str
) -> None:
    """The sum of a money column must equal the sum in the source table, compared in whole cents."""
    # cents are integers: float sums of 100k amounts are never exact, so no tolerance is needed.
    # Both sides round each amount to the cent first, so a sub-cent amount cannot make a correct load differ.
    got = int((datasets[name][column] * 100).round().sum())
    with engine.connect() as conn:
        expected = conn.execute(text(f"SELECT SUM(ROUND({source_column} * 100)) FROM {source}")).scalar()
    if expected is None:  # SUM of an empty table is NULL
        raise GrainValidationError(f"revenue: {source} is empty, nothing to check against")
    expected = int(expected)
    if got != expected:
        raise GrainValidationError(
            f"revenue: SUM({column}) in {name} is {got / 100:.2f}, "
            f"SUM({source_column}) in {source} is {expected / 100:.2f} "
            f"(difference {(got - expected) / 100:+.2f})"
        )


def validate_grain(datasets: dict[str, pd.DataFrame], engine: Engine) -> None:
    """Raise GrainValidationError if a dataset breaks its contract or grain (README section 7)."""
    _check_not_empty(datasets)
    _check_columns(datasets)
    _check_unique(datasets, "pedidos", ["order_id"])
    _check_unique(datasets, "vendedores", ["seller_id"])
    _check_unique(datasets, "catalogo_productos", ["order_id", "order_item_id"])
    _check_unpaid_share(datasets)
    _check_revenue(datasets, engine, "pedidos", "payment_total", "order_payments", "payment_value")
    _check_revenue(datasets, engine, "catalogo_productos", "price", "order_items", "price")
    _check_revenue(datasets, engine, "vendedores", "revenue", "order_items", "price")
