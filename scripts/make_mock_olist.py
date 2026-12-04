"""Generate a small, deterministic mock of the 9 raw Olist CSVs (issue #159).

Same file names, columns and value formats as the Kaggle files in kaggle/, so
`scripts/load_olist.py` and the SQL queries can run on it. Committed under
tests/fixtures/olist_mock/ so pytest and CI need no Kaggle download.

Every id starts with "mock". Edge cases are planted on purpose, see EDGE_CASES.

    python scripts/make_mock_olist.py [output_dir]
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "olist_mock"
SEED = 42
N_CUSTOMERS = 120
N_SELLERS = 8
N_PRODUCTS = 40
N_ORDERS = 150
FIRST_DATE = pd.Timestamp("2017-01-01")
LAST_DATE = pd.Timestamp("2018-08-31")

CITIES_BY_STATE = {"SP": "sao paulo", "RJ": "rio de janeiro", "MG": "belo horizonte", "BA": "salvador", "RS": "porto alegre"}
STATE_ZIP_PREFIX = {"SP": "01037", "RJ": "20040", "MG": "30140", "BA": "40020", "RS": "90010"}
STATE_WEIGHTS = [0.45, 0.2, 0.15, 0.1, 0.1]
CATEGORIES = {
    "beleza_saude": "health_beauty",
    "cama_mesa_banho": "bed_bath_table",
    "esporte_lazer": "sports_leisure",
    "informatica_acessorios": "computers_accessories",
    "portateis_cozinha_e_preparadores_de_alimentos": None,  # translation row missing, like the real file
}
STATUS_WEIGHTS = {"delivered": 0.9, "shipped": 0.04, "canceled": 0.03, "processing": 0.03}
PAYMENT_TYPES = {"credit_card": 0.75, "boleto": 0.2, "voucher": 0.05}

# Planted so the app and the queries meet the awkward rows of the real data.
EDGE_CASES = (
    "2 orders with no payment row, "
    "3 products with no category, "
    "1 order paid in two payments, "
    "reviews without comment (most of them), "
    "1 customer_unique_id with 2 customers (repeat buyer), "
    "1 order delivered after its estimated date (late), "
    "canceled/shipped/processing orders with no delivery date"
)


def build_geolocation() -> pd.DataFrame:
    return pd.DataFrame({
        "geolocation_zip_code_prefix": list(STATE_ZIP_PREFIX.values()),
        "geolocation_lat": [-23.5456, -22.9068, -19.9167, -12.9714, -30.0346],
        "geolocation_lng": [-46.6393, -43.1729, -43.9345, -38.5014, -51.2177],
        "geolocation_city": list(CITIES_BY_STATE.values()),
        "geolocation_state": list(CITIES_BY_STATE),
    })


def build_customers(rng: np.random.Generator) -> pd.DataFrame:
    states = rng.choice(list(CITIES_BY_STATE), size=N_CUSTOMERS, p=STATE_WEIGHTS)
    unique_ids = [f"mock_unique_{i:04d}" for i in range(N_CUSTOMERS)]
    unique_ids[1] = unique_ids[0]  # repeat buyer: 2 customer_id, 1 person
    return pd.DataFrame({
        "customer_id": [f"mock_customer_{i:04d}" for i in range(N_CUSTOMERS)],
        "customer_unique_id": unique_ids,
        "customer_zip_code_prefix": [STATE_ZIP_PREFIX[s] for s in states],
        "customer_city": [CITIES_BY_STATE[s] for s in states],
        "customer_state": states,
    })


def build_sellers(rng: np.random.Generator) -> pd.DataFrame:
    states = rng.choice(list(CITIES_BY_STATE), size=N_SELLERS, p=STATE_WEIGHTS)
    return pd.DataFrame({
        "seller_id": [f"mock_seller_{i:03d}" for i in range(N_SELLERS)],
        "seller_zip_code_prefix": [STATE_ZIP_PREFIX[s] for s in states],
        "seller_city": [CITIES_BY_STATE[s] for s in states],
        "seller_state": states,
    })


def build_products(rng: np.random.Generator) -> pd.DataFrame:
    names = rng.choice(list(CATEGORIES), size=N_PRODUCTS).astype(object)
    names[:3] = None  # products with no category
    return pd.DataFrame({
        "product_id": [f"mock_product_{i:03d}" for i in range(N_PRODUCTS)],
        "product_category_name": names,
        "product_name_lenght": rng.integers(20, 60, N_PRODUCTS),  # sic: misspelled in the Kaggle file
        "product_description_lenght": rng.integers(100, 900, N_PRODUCTS),
        "product_photos_qty": rng.integers(1, 6, N_PRODUCTS),
        "product_weight_g": rng.integers(100, 5000, N_PRODUCTS),
        "product_length_cm": rng.integers(10, 60, N_PRODUCTS),
        "product_height_cm": rng.integers(5, 40, N_PRODUCTS),
        "product_width_cm": rng.integers(5, 40, N_PRODUCTS),
    })


def build_translation() -> pd.DataFrame:
    rows = [(pt, en) for pt, en in CATEGORIES.items() if en]
    return pd.DataFrame(rows, columns=["product_category_name", "product_category_name_english"])


def build_orders(rng: np.random.Generator, customers: pd.DataFrame) -> pd.DataFrame:
    days = (LAST_DATE - FIRST_DATE).days
    purchase = FIRST_DATE + pd.to_timedelta(rng.integers(0, days, N_ORDERS), unit="D") \
        + pd.to_timedelta(rng.integers(0, 86400, N_ORDERS), unit="s")
    status = rng.choice(list(STATUS_WEIGHTS), size=N_ORDERS, p=list(STATUS_WEIGHTS.values()))
    delivered = status == "delivered"
    approved = purchase + pd.to_timedelta(rng.integers(1, 24, N_ORDERS), unit="h")
    carrier = approved + pd.to_timedelta(rng.integers(1, 4, N_ORDERS), unit="D")
    customer_delivery = carrier + pd.to_timedelta(rng.integers(3, 15, N_ORDERS), unit="D")
    estimated = (purchase + pd.to_timedelta(rng.integers(15, 30, N_ORDERS), unit="D")).normalize()
    orders = pd.DataFrame({
        "order_id": [f"mock_order_{i:04d}" for i in range(N_ORDERS)],
        "customer_id": rng.choice(customers["customer_id"], size=N_ORDERS),
        "order_status": status,
        "order_purchase_timestamp": purchase,
        "order_approved_at": approved,
        "order_delivered_carrier_date": carrier.where(delivered | (status == "shipped")),
        "order_delivered_customer_date": customer_delivery.where(delivered),
        "order_estimated_delivery_date": estimated,
    })
    orders.loc[orders.index[:3], "order_status"] = "delivered"  # make sure the late case below is delivered
    orders.loc[0, "order_delivered_customer_date"] = orders.loc[0, "order_estimated_delivery_date"] + pd.Timedelta(days=5)
    return orders


def build_order_items(rng: np.random.Generator, orders: pd.DataFrame, products: pd.DataFrame, sellers: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for order_id, purchase in zip(orders["order_id"], orders["order_purchase_timestamp"]):
        for item_id in range(1, rng.choice([1, 2, 3], p=[0.85, 0.1, 0.05]) + 1):
            rows.append({
                "order_id": order_id,
                "order_item_id": item_id,
                "product_id": rng.choice(products["product_id"]),
                "seller_id": rng.choice(sellers["seller_id"]),
                "shipping_limit_date": purchase + pd.Timedelta(days=int(rng.integers(2, 6))),
                "price": round(float(rng.uniform(10, 300)), 2),
                "freight_value": round(float(rng.uniform(5, 40)), 2),
            })
    return pd.DataFrame(rows)


def build_order_payments(rng: np.random.Generator, order_items: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    order_value = (order_items["price"] + order_items["freight_value"]).groupby(order_items["order_id"]).sum()
    unpaid = set(orders["order_id"].iloc[[10, 11]])  # 2 orders with no payment
    split = orders["order_id"].iloc[5]  # 1 order paid in 2 payments
    rows = []
    for order_id, value in order_value.items():
        if order_id in unpaid:
            continue
        payment_type = rng.choice(list(PAYMENT_TYPES), p=list(PAYMENT_TYPES.values()))
        installments = int(rng.integers(1, 10)) if payment_type == "credit_card" else 1
        parts = [value / 2, value - round(value / 2, 2)] if order_id == split else [value]
        for sequential, part in enumerate(parts, start=1):
            rows.append({
                "order_id": order_id, "payment_sequential": sequential, "payment_type": payment_type,
                "payment_installments": installments, "payment_value": round(float(part), 2),
            })
    return pd.DataFrame(rows)


def build_order_reviews(rng: np.random.Generator, orders: pd.DataFrame) -> pd.DataFrame:
    reviewed = orders[orders["order_status"] == "delivered"]
    n = len(reviewed)
    created = reviewed["order_delivered_customer_date"].dt.normalize() + pd.Timedelta(days=1)
    has_comment = rng.random(n) < 0.3
    return pd.DataFrame({
        "review_id": [f"mock_review_{i:04d}" for i in range(n)],
        "order_id": reviewed["order_id"].to_numpy(),
        "review_score": rng.choice([1, 2, 3, 4, 5], size=n, p=[0.11, 0.03, 0.08, 0.19, 0.59]),
        "review_comment_title": np.where(has_comment, "titulo", None),
        "review_comment_message": np.where(has_comment, "mensagem de teste", None),
        "review_creation_date": created.to_numpy(),
        "review_answer_timestamp": (created + pd.Timedelta(hours=20)).to_numpy(),
    })


def build_all(seed: int = SEED) -> dict[str, pd.DataFrame]:
    """Return the 9 mock tables keyed by their Kaggle CSV file name."""
    rng = np.random.default_rng(seed)
    customers = build_customers(rng)
    sellers = build_sellers(rng)
    products = build_products(rng)
    orders = build_orders(rng, customers)
    order_items = build_order_items(rng, orders, products, sellers)
    return {
        "olist_customers_dataset.csv": customers,
        "olist_geolocation_dataset.csv": build_geolocation(),
        "olist_order_items_dataset.csv": order_items,
        "olist_order_payments_dataset.csv": build_order_payments(rng, order_items, orders),
        "olist_order_reviews_dataset.csv": build_order_reviews(rng, orders),
        "olist_orders_dataset.csv": orders,
        "olist_products_dataset.csv": products,
        "olist_sellers_dataset.csv": sellers,
        "product_category_name_translation.csv": build_translation(),
    }


def main(output_dir: Path = DEFAULT_OUTPUT_DIR) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    for file_name, table in build_all().items():
        table.to_csv(output_dir / file_name, index=False, date_format="%Y-%m-%d %H:%M:%S")
        print(file_name, len(table))
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT_DIR))
