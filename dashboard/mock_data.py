"""Generate mock CSVs that follow the CSV contract (README section 5).

Local stand-in for the dashboard until the ETL writes the real files: every id
starts with "mock-", and output/*.csv is git-ignored. Run it in Docker:

    docker compose run --rm --no-deps -v ./dashboard:/app/dashboard etl python dashboard/mock_data.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
SEED = 42

N_CUSTOMERS = 3500
N_SELLERS = 60
REPEAT_CUSTOMER_SHARE = 0.12
ORDERS_WITHOUT_PAYMENT = 2
FIRST_PURCHASE_DATE = "2016-09-04"
LAST_PURCHASE_DATE = "2018-08-31"

PEDIDOS_COLUMNS = [
    "order_id", "customer_unique_id", "customer_state", "purchase_date",
    "purchase_year", "purchase_month", "order_status", "payment_total",
    "delivery_days", "is_late", "review_score",
]
VENDEDORES_COLUMNS = [
    "seller_id", "seller_state", "n_orders", "n_items", "revenue", "avg_review_score",
]
CATALOGO_COLUMNS = [
    "order_id", "order_item_id", "category_en", "seller_id", "price",
    "freight_value", "purchase_year", "customer_state",
]

STATE_WEIGHTS = {
    "SP": 42, "RJ": 13, "MG": 12, "RS": 5.5, "PR": 5, "SC": 3.7, "BA": 3.4,
    "DF": 2.2, "GO": 2, "ES": 2, "PE": 1.7, "CE": 1.3, "PA": 1, "MT": 0.9,
    "MA": 0.7, "MS": 0.7,
}
ORDER_STATUS_WEIGHTS = {
    "delivered": 90, "shipped": 3, "canceled": 3, "invoiced": 1.5,
    "processing": 1.5, "unavailable": 1,
}
CATEGORY_WEIGHTS = {
    "bed_bath_table": 10, "health_beauty": 9, "sports_leisure": 8,
    "furniture_decor": 7, "computers_accessories": 7, "housewares": 6,
    "watches_gifts": 5, "telephony": 4, "garden_tools": 4, "auto": 4,
    "toys": 4, "cool_stuff": 3,
    "portateis_cozinha_e_preparadores_de_alimentos": 1,  # no English translation
    "unknown": 2,  # product without category
}
ITEMS_PER_ORDER_WEIGHTS = {1: 85, 2: 10, 3: 5}
REVIEW_SCORE_WEIGHTS = {1: 11, 2: 3, 3: 8, 4: 19, 5: 59}
LATE_REVIEW_SCORE_WEIGHTS = {1: 45, 2: 15, 3: 15, 4: 15, 5: 10}  # late orders get worse reviews, as in Olist
# Extra days of delivery in the slower states, so the late rate differs between states.
SLOW_STATE_EXTRA_DAYS = {"BA": 6, "PE": 7, "CE": 8, "PA": 9, "MA": 9, "RJ": 3}
MISSING_REVIEW_SHARE = 0.015


def main() -> None:
    rng = np.random.default_rng(SEED)
    sellers = generate_sellers(rng)
    orders = generate_orders(rng)
    items = generate_items(orders, sellers, rng)
    pedidos = build_pedidos(orders, items, rng)
    datasets = {
        "pedidos": pedidos,
        "vendedores": build_vendedores(items, sellers, pedidos),
        "catalogo_productos": build_catalogo(items, pedidos),
    }
    check_datasets(datasets)
    write_datasets(datasets)


def generate_sellers(rng: np.random.Generator) -> pd.DataFrame:
    return pd.DataFrame({
        "seller_id": [f"mock-seller-{i:03d}" for i in range(1, N_SELLERS + 1)],
        "seller_state": pick(STATE_WEIGHTS, N_SELLERS, rng),
    })


def generate_orders(rng: np.random.Generator) -> pd.DataFrame:
    customers = generate_customers(rng)
    orders = customers.loc[customers.index.repeat(customers["n_orders"])]
    orders = orders.drop(columns="n_orders").reset_index(drop=True)
    orders.insert(0, "order_id", [f"mock-order-{i:04d}" for i in range(1, len(orders) + 1)])
    orders["purchase_date"] = pick_purchase_dates(len(orders), rng)
    orders["order_status"] = pick(ORDER_STATUS_WEIGHTS, len(orders), rng)
    return orders


def generate_customers(rng: np.random.Generator) -> pd.DataFrame:
    is_repeat = rng.random(N_CUSTOMERS) < REPEAT_CUSTOMER_SHARE
    return pd.DataFrame({
        "customer_unique_id": [f"mock-customer-{i:04d}" for i in range(1, N_CUSTOMERS + 1)],
        "customer_state": pick(STATE_WEIGHTS, N_CUSTOMERS, rng),
        "n_orders": np.where(is_repeat, rng.integers(2, 4, N_CUSTOMERS), 1),
    })


def pick_purchase_dates(count: int, rng: np.random.Generator) -> pd.Series:
    """Dates over the Olist period, more frequent over time like the real data."""
    days = pd.date_range(FIRST_PURCHASE_DATE, LAST_PURCHASE_DATE, freq="D")
    growth = np.linspace(0.05, 1.0, len(days))
    return pd.Series(rng.choice(days, size=count, p=growth / growth.sum()))


def generate_items(orders: pd.DataFrame, sellers: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    items_per_order = pick(ITEMS_PER_ORDER_WEIGHTS, len(orders), rng)
    items = pd.DataFrame({"order_id": orders["order_id"].repeat(items_per_order).to_numpy()})
    items["order_item_id"] = items.groupby("order_id").cumcount() + 1
    items["category_en"] = pick(CATEGORY_WEIGHTS, len(items), rng)
    items["seller_id"] = rng.choice(sellers["seller_id"], size=len(items))
    items["price"] = rng.lognormal(4.3, 0.8, len(items)).clip(5, 3000).round(2)
    items["freight_value"] = (rng.gamma(2, 10, len(items)) + 5).round(2)
    return items


def build_pedidos(orders: pd.DataFrame, items: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    pedidos = orders.copy()
    pedidos["purchase_year"] = pedidos["purchase_date"].dt.year
    pedidos["purchase_month"] = pedidos["purchase_date"].dt.month
    pedidos["purchase_date"] = pedidos["purchase_date"].dt.date
    pedidos["payment_total"] = payment_totals(pedidos, items, rng)
    pedidos["delivery_days"], pedidos["is_late"] = delivery_outcomes(pedidos, rng)
    pedidos["review_score"] = review_scores(pedidos["is_late"], rng)
    return pedidos[PEDIDOS_COLUMNS]


def payment_totals(pedidos: pd.DataFrame, items: pd.DataFrame, rng: np.random.Generator) -> pd.Series:
    """Items plus freight; a few orders have no payment row, so an empty payment_total (README 5.5)."""
    item_totals = (items["price"] + items["freight_value"]).groupby(items["order_id"]).sum()
    totals = pedidos["order_id"].map(item_totals).round(2)
    unpaid = rng.choice(len(pedidos), size=ORDERS_WITHOUT_PAYMENT, replace=False)
    totals.iloc[unpaid] = np.nan
    return totals


def delivery_outcomes(pedidos: pd.DataFrame, rng: np.random.Generator) -> tuple[pd.Series, pd.Series]:
    """Days to delivery and lateness, empty when the order is not delivered (README 5.5)."""
    count = len(pedidos)
    extra_days = pedidos["customer_state"].map(SLOW_STATE_EXTRA_DAYS).fillna(0).to_numpy()
    delivery_days = (rng.gamma(2.5, 5, count) + 2 + extra_days).round().astype(int)
    estimated_days = rng.integers(15, 36, count)
    delivered = pedidos["order_status"].eq("delivered").to_numpy()
    days = pd.Series(np.where(delivered, delivery_days, pd.NA), dtype="Int64")
    is_late = (delivery_days > estimated_days).astype(int)
    late = pd.Series(np.where(delivered, is_late, pd.NA), dtype="Int64")
    return days, late


def review_scores(is_late: pd.Series, rng: np.random.Generator) -> pd.Series:
    """One score per order, lower when the delivery was late; empty when the order has no review (README 5.5)."""
    count = len(is_late)
    on_time = pick(REVIEW_SCORE_WEIGHTS, count, rng)
    late = pick(LATE_REVIEW_SCORE_WEIGHTS, count, rng)
    scores = pd.Series(np.where(is_late.eq(1).fillna(False).to_numpy(), late, on_time), dtype="float")
    missing = rng.random(count) < MISSING_REVIEW_SHARE
    missing[0] = True  # guarantee at least one order without review
    return scores.mask(missing)


def build_catalogo(items: pd.DataFrame, pedidos: pd.DataFrame) -> pd.DataFrame:
    order_context = pedidos[["order_id", "purchase_year", "customer_state"]]
    return items.merge(order_context, on="order_id", how="left")[CATALOGO_COLUMNS]


def build_vendedores(items: pd.DataFrame, sellers: pd.DataFrame, pedidos: pd.DataFrame) -> pd.DataFrame:
    """Aggregated from the items, so the three files agree by construction."""
    per_seller = items.groupby("seller_id").agg(
        n_orders=("order_id", "nunique"), n_items=("order_item_id", "size"), revenue=("price", "sum")
    )
    per_seller["revenue"] = per_seller["revenue"].round(2)
    per_seller["avg_review_score"] = average_review_per_seller(items, pedidos)
    vendedores = sellers.merge(per_seller.reset_index(), on="seller_id", how="inner")
    return vendedores[VENDEDORES_COLUMNS]


def average_review_per_seller(items: pd.DataFrame, pedidos: pd.DataFrame) -> pd.Series:
    """Mean over distinct (seller, order) pairs, so multi-item orders count once (README 5.5)."""
    seller_orders = items[["seller_id", "order_id"]].drop_duplicates()
    scored = seller_orders.merge(pedidos[["order_id", "review_score"]], on="order_id")
    return scored.groupby("seller_id")["review_score"].mean().round(2)


def pick(weights: dict, count: int, rng: np.random.Generator) -> np.ndarray:
    values = list(weights)
    probabilities = np.array(list(weights.values()), dtype=float)
    return rng.choice(values, size=count, p=probabilities / probabilities.sum())


def check_datasets(datasets: dict[str, pd.DataFrame]) -> None:
    """Raise with every failed check, so nothing is written from broken data."""
    pedidos, vendedores, catalogo = (
        datasets["pedidos"], datasets["vendedores"], datasets["catalogo_productos"]
    )
    failures = (
        contract_failures(pedidos, vendedores, catalogo)
        + consistency_failures(pedidos, vendedores, catalogo)
        + null_rule_failures(pedidos, catalogo)
        + coverage_failures(pedidos, catalogo)
    )
    if failures:
        raise ValueError("Mock data checks failed:\n- " + "\n- ".join(failures))


def contract_failures(pedidos, vendedores, catalogo) -> list[str]:
    checks = {
        "pedidos columns differ from the contract": list(pedidos.columns) == PEDIDOS_COLUMNS,
        "vendedores columns differ from the contract": list(vendedores.columns) == VENDEDORES_COLUMNS,
        "catalogo_productos columns differ from the contract": list(catalogo.columns) == CATALOGO_COLUMNS,
        "order_id is not unique in pedidos": pedidos["order_id"].is_unique,
        "seller_id is not unique in vendedores": vendedores["seller_id"].is_unique,
        "(order_id, order_item_id) is not unique in catalogo_productos":
            not catalogo.duplicated(["order_id", "order_item_id"]).any(),
        "an id does not start with 'mock-'": all_ids_are_mock(pedidos, vendedores),
    }
    return [message for message, passed in checks.items() if not passed]


def all_ids_are_mock(pedidos: pd.DataFrame, vendedores: pd.DataFrame) -> bool:
    ids = pd.concat([pedidos["order_id"], pedidos["customer_unique_id"], vendedores["seller_id"]])
    return ids.str.startswith("mock-").all()


def consistency_failures(pedidos, vendedores, catalogo) -> list[str]:
    order_context = catalogo.merge(pedidos, on="order_id", how="left", suffixes=("", "_order"))
    recomputed = catalogo.groupby("seller_id").agg(
        n_orders=("order_id", "nunique"), n_items=("order_item_id", "size"), revenue=("price", "sum")
    )
    sellers = vendedores.set_index("seller_id").loc[recomputed.index]
    checks = {
        "an item's order is missing from pedidos": order_context["order_status"].notna().all(),
        "an item's year or state differs from its order":
            order_context["purchase_year"].eq(order_context["purchase_year_order"]).all()
            and order_context["customer_state"].eq(order_context["customer_state_order"]).all(),
        "an item's seller is missing from vendedores": catalogo["seller_id"].isin(vendedores["seller_id"]).all(),
        "vendedores counts or revenue differ from the items":
            sellers[["n_orders", "n_items"]].equals(recomputed[["n_orders", "n_items"]])
            and np.allclose(sellers["revenue"], recomputed["revenue"], atol=0.01),
    }
    return [message for message, passed in checks.items() if not passed]


def null_rule_failures(pedidos, catalogo) -> list[str]:
    delivered = pedidos["order_status"].eq("delivered")
    delivery = pedidos[["delivery_days", "is_late"]]
    checks = {
        "no order has an empty payment_total": pedidos["payment_total"].isna().any(),
        "an order has payment_total = 0 (it should be empty)": not pedidos["payment_total"].eq(0).any(),
        "no order has an empty review_score": pedidos["review_score"].isna().any(),
        "a delivered order lacks delivery_days or is_late": delivery[delivered].notna().all(axis=None),
        "an undelivered order has delivery_days or is_late": delivery[~delivered].isna().all(axis=None),
        "category_en has an empty value": catalogo["category_en"].notna().all(),
        "no item has category 'unknown'": catalogo["category_en"].eq("unknown").any(),
    }
    return [message for message, passed in checks.items() if not passed]


def late_orders_score_lower(pedidos) -> bool:
    mean_score = pedidos.groupby("is_late")["review_score"].mean()
    return mean_score.loc[1] < mean_score.loc[0]


def coverage_failures(pedidos, catalogo) -> list[str]:
    orders_per_customer = pedidos["customer_unique_id"].value_counts()
    items_per_order = catalogo["order_id"].value_counts()
    checks = {
        "years 2016, 2017 and 2018 are not all present": {2016, 2017, 2018} <= set(pedidos["purchase_year"]),
        "fewer than 10 customer states": pedidos["customer_state"].nunique() >= 10,
        "no repeat customer": (orders_per_customer >= 2).any(),
        "no late delivery, or most deliveries are late": 0 < pedidos["is_late"].mean() < 0.5,
        "late orders do not score lower than on-time ones": late_orders_score_lower(pedidos),
        "fewer than 3 states with 100 delivered orders": (pedidos["customer_state"][pedidos["is_late"].notna()]
                                                         .value_counts() >= 100).sum() >= 3,
        "order_status lacks delivered or canceled": {"delivered", "canceled"} <= set(pedidos["order_status"]),
        "fewer than 10 categories": catalogo["category_en"].nunique() >= 10,
        "no order with several items": (items_per_order >= 2).any(),
    }
    return [message for message, passed in checks.items() if not passed]


def write_datasets(datasets: dict[str, pd.DataFrame]) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    for name, dataset in datasets.items():
        path = OUTPUT_DIR / f"{name}.csv"
        dataset.to_csv(path, index=False)
        print(f"{path.name}: {len(dataset)} rows")
    print("Mock data written (ids start with 'mock-'; the real ETL overwrites these files).")


if __name__ == "__main__":
    main()
