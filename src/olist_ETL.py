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