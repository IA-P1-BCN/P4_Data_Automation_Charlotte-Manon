import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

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


def db_url() -> URL:
    # URL.create escapes special characters in the password (an f-string would not)
    return URL.create(
        "mysql+mysqlconnector",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        database=os.environ["DB_NAME"],
    )


def convert_dates(df: pd.DataFrame) -> pd.DataFrame:
    # CSV dates arrive as text; without this MySQL would store them as TEXT
    for col in df.columns:
        if col.endswith(("_date", "_timestamp", "_at")):
            df[col] = pd.to_datetime(df[col])
    return df


def main() -> None:
    load_dotenv()
    engine = create_engine(db_url())
    for csv_name, table in TABLES.items():
        df = convert_dates(pd.read_csv(KAGGLE_DIR / csv_name))
        # replace = drop and recreate the table, so the script can be re-run safely
        df.to_sql(table, engine, if_exists="replace", index=False, chunksize=10000)
        print(table, len(df))


if __name__ == "__main__":
    main()
