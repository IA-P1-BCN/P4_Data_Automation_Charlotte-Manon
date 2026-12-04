import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.config import get_db_url

# kaggle/ sits at the project root (git-ignored, mounted read-only in Docker)
KAGGLE_DIR = Path(__file__).resolve().parent.parent / "kaggle"

TABLES = {
    "olist_customers_dataset.csv": "customers",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "olist_geolocation_dataset.csv": "geolocation",
    "product_category_name_translation.csv": "categoria_traduccion",
}


def convert_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy where the date columns are real dates (CSV dates arrive as text)."""
    df = df.copy()
    for col in df.columns:
        if col.endswith(("_date", "_timestamp", "_at")):
            df[col] = pd.to_datetime(df[col])  # without this MySQL would store them as TEXT
    return df


def load_table(df: pd.DataFrame, table: str, engine: Engine) -> int:
    """Replace the table with df and check MySQL really holds every row. Returns the row count."""
    # replace = drop and recreate the table, so the script can be re-run safely
    df.to_sql(table, engine, if_exists="replace", index=False, chunksize=10000)
    with engine.connect() as conn:
        stored = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
    if stored != len(df):
        raise RuntimeError(f"{table}: {len(df)} rows in the CSV but {stored} in MySQL")
    return len(df)


def main(kaggle_dir: Path = KAGGLE_DIR, engine: Engine | None = None) -> int:
    """Load the 9 Kaggle CSV files into MySQL. Returns the exit code (0 = ok, 1 = failure)."""
    try:
        engine = engine or create_engine(get_db_url())
        for csv_name, table in TABLES.items():
            df = convert_dates(pd.read_csv(kaggle_dir / csv_name))
            print(table, load_table(df, table, engine))
    except FileNotFoundError as e:
        return _fail(f"Missing file {e.filename}. Unzip the Kaggle dataset into kaggle/ (README, step 5)")
    except (ValueError, RuntimeError, SQLAlchemyError) as e:
        return _fail(f"{e} (check .env and that MySQL is up; tables loaded before this one are already replaced)")
    return 0


def _fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    load_dotenv()  # read .env here, not at import, so importing this module has no side effect
    sys.exit(main())
