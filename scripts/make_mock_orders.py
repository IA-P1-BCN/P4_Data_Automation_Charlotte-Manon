"""Add about 50 mock orders on top of the 9 real Kaggle CSV files (#176), to demo the automatic refresh.

Reads `kaggle/` and writes a second folder (default `kaggle_update/`, git-ignored) with the same 9 files: every real
row is kept byte for byte and the new rows come after. The new rows go into 5 files (customers, orders, order_items,
order_payments, order_reviews); the 4 other files are copied unchanged. Ids start with "mock-". The orders are dated
in the last busy month of the real data and reuse real products, sellers, prices and customer places.

    python -m scripts.make_mock_orders [--base kaggle] [--out kaggle_update] [--orders 50] [--seed 42]

Then watch the new folder: INPUT_DIR=./kaggle_update docker compose --profile tools up -d watcher
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.load_olist import TABLES

ROOT = Path(__file__).resolve().parent.parent
CUSTOMERS, ORDERS, ITEMS, PAYMENTS, REVIEWS = (
    "olist_customers_dataset.csv", "olist_orders_dataset.csv", "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv", "olist_order_reviews_dataset.csv",
)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Columns the Kaggle files write between quotes: the new rows copy that look (cosmetic, pandas reads both).
QUOTED_COLUMNS = {
    CUSTOMERS: {"customer_id", "customer_unique_id", "customer_zip_code_prefix"},
    ORDERS: {"customer_id"},
    ITEMS: {"order_id", "product_id", "seller_id"},
    PAYMENTS: set(),
    REVIEWS: {"review_id", "order_id"},
}

BUSY_MONTH_SHARE = 0.5  # the month of the new orders has at least this share of the busiest month's orders
NOT_DELIVERED = ("shipped", "shipped", "shipped", "canceled", "canceled", "processing")  # 12 % of the orders
NOT_DELIVERED_SHARE = 0.12
LATE_ORDERS = 3
REPEAT_BUYER_SHARE = 0.1
SPLIT_PAYMENT_SHARE = 0.12  # orders paid in two parts (credit card + voucher)
REVIEWED_SHARE = 0.9  # of the delivered orders
COMMENT_SHARE = 0.3
ITEMS_PER_ORDER = {1: 0.85, 2: 0.10, 3: 0.05}
PAYMENT_TYPE_SHARES = {"credit_card": 0.76, "boleto": 0.20, "voucher": 0.03, "debit_card": 0.01}
REVIEW_SCORE_SHARES = {1: 0.11, 2: 0.03, 3: 0.08, 4: 0.19, 5: 0.59}


def read_base(base_dir: Path) -> dict[str, pd.DataFrame]:
    """The real tables used to sample from, as text (so values come back exactly as written)."""
    return {name: pd.read_csv(base_dir / name, dtype=str, keep_default_na=False)
            for name in (CUSTOMERS, ORDERS, ITEMS, PAYMENTS)}


def last_busy_month(orders: pd.DataFrame) -> pd.Period:
    """Last month with at least BUSY_MONTH_SHARE of the busiest month's orders (the last months are thin)."""
    per_month = pd.to_datetime(orders["order_purchase_timestamp"]).dt.to_period("M").value_counts().sort_index()
    return per_month[per_month >= BUSY_MONTH_SHARE * per_month.max()].index[-1]


def seconds(values) -> pd.TimedeltaIndex:
    return pd.to_timedelta(values, unit="s")


def build_orders(rng: np.random.Generator, n: int, month: pd.Period) -> pd.DataFrame:
    """The new orders: purchase dates in `month`, a status each, and delivery dates that follow the status."""
    not_delivered = list(NOT_DELIVERED[:round(n * NOT_DELIVERED_SHARE)])
    status = rng.permutation(["delivered"] * (n - len(not_delivered)) + not_delivered)
    purchase = month.start_time + seconds(np.sort(rng.integers(0, month.days_in_month * 86400, n)))
    approved = purchase + seconds(rng.integers(600, 86400, n))
    carrier = approved + seconds(rng.integers(86400, 3 * 86400, n))
    estimated = (purchase + seconds(rng.integers(18, 31, n) * 86400)).normalize()
    on_time = estimated - seconds(rng.integers(1, 8, n) * 86400) + seconds(rng.integers(0, 12 * 3600, n))
    late_positions = np.flatnonzero(status == "delivered")[:LATE_ORDERS]
    late = estimated + seconds(rng.integers(1, 6, n) * 86400) + seconds(rng.integers(0, 12 * 3600, n))
    delivery = on_time.where(~np.isin(np.arange(n), late_positions), late)
    has_carrier = np.isin(status, ["delivered", "shipped"])
    return pd.DataFrame({
        "order_id": [f"mock-order-{i:03d}" for i in range(1, n + 1)],
        "customer_id": [f"mock-customer-{i:03d}" for i in range(1, n + 1)],
        "order_status": status,
        "order_purchase_timestamp": purchase,
        "order_approved_at": approved,
        "order_delivered_carrier_date": carrier.where(has_carrier),
        "order_delivered_customer_date": delivery.where(status == "delivered"),
        "order_estimated_delivery_date": estimated,
    })


def build_customers(rng: np.random.Generator, base_customers: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """One customer per order, living where a real customer lives; some are real people coming back."""
    n = len(orders)
    places = base_customers.iloc[rng.integers(0, len(base_customers), n)].reset_index(drop=True)
    unique_ids = [f"mock-unique-{i:03d}" for i in range(1, n + 1)]
    repeat_buyers = max(1, round(n * REPEAT_BUYER_SHARE))
    unique_ids[:repeat_buyers] = places["customer_unique_id"][:repeat_buyers]  # same real person, new customer_id
    return pd.DataFrame({
        "customer_id": orders["customer_id"], "customer_unique_id": unique_ids,
        "customer_zip_code_prefix": places["customer_zip_code_prefix"], "customer_city": places["customer_city"],
        "customer_state": places["customer_state"],
    })


def build_items(rng: np.random.Generator, base_items: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """1 to 3 items per order, copied from random real items (real product, seller, price and freight)."""
    per_order = rng.choice(list(ITEMS_PER_ORDER), size=len(orders), p=list(ITEMS_PER_ORDER.values()))
    sampled = base_items.iloc[rng.integers(0, len(base_items), per_order.sum())].reset_index(drop=True)
    order_position = np.repeat(np.arange(len(orders)), per_order)
    purchase = pd.to_datetime(orders["order_purchase_timestamp"]).to_numpy()[order_position]
    return pd.DataFrame({
        "order_id": orders["order_id"].to_numpy()[order_position],
        "order_item_id": np.concatenate([np.arange(1, k + 1) for k in per_order]).astype(str),
        "product_id": sampled["product_id"], "seller_id": sampled["seller_id"],
        "shipping_limit_date": pd.to_datetime(purchase) + seconds(rng.integers(2 * 86400, 7 * 86400, len(sampled))),
        "price": sampled["price"], "freight_value": sampled["freight_value"],
    })


def build_payments(rng: np.random.Generator, base_payments: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    """Each order is paid in full: the payments add up to its items (price + freight), to the cent."""
    due = (items["price"].astype(float) + items["freight_value"].astype(float)).groupby(items["order_id"]).sum()
    order_ids = list(due.index)
    split = set(rng.choice(len(order_ids), size=max(1, round(len(order_ids) * SPLIT_PAYMENT_SHARE)), replace=False))
    types = rng.choice(list(PAYMENT_TYPE_SHARES), size=len(order_ids), p=list(PAYMENT_TYPE_SHARES.values()))
    card_installments = base_payments.loc[base_payments["payment_type"] == "credit_card", "payment_installments"]
    rows = []
    for position, (order_id, total) in enumerate(due.round(2).items()):
        payment_type = "credit_card" if position in split else types[position]
        installments = str(rng.choice(card_installments)) if payment_type == "credit_card" else "1"
        if position in split:
            card_part = round(total * 0.7, 2)
            rows.append((order_id, "1", payment_type, installments, card_part))
            rows.append((order_id, "2", "voucher", "1", round(total - card_part, 2)))
        else:
            rows.append((order_id, "1", payment_type, installments, total))
    payments = pd.DataFrame(rows, columns=["order_id", "payment_sequential", "payment_type", "payment_installments",
                                           "payment_value"])
    payments["payment_value"] = payments["payment_value"].map("{:.2f}".format)
    return payments


def build_reviews(rng: np.random.Generator, orders: pd.DataFrame) -> pd.DataFrame:
    """A review for most delivered orders, the day after the delivery; most reviews have no comment."""
    delivered = orders[orders["order_status"] == "delivered"]
    reviewed = delivered[rng.random(len(delivered)) < REVIEWED_SHARE]
    n = len(reviewed)
    commented = rng.random(n) < COMMENT_SHARE
    created = pd.to_datetime(reviewed["order_delivered_customer_date"]).dt.normalize() + pd.Timedelta(days=1)
    return pd.DataFrame({
        "review_id": [f"mock-review-{i:03d}" for i in range(1, n + 1)],
        "order_id": reviewed["order_id"].to_numpy(),
        "review_score": rng.choice(list(REVIEW_SCORE_SHARES), size=n, p=list(REVIEW_SCORE_SHARES.values())).astype(str),
        "review_comment_title": np.where(commented, "mock title", ""),
        "review_comment_message": np.where(commented, "mock comment", ""),
        "review_creation_date": created.to_numpy(),
        "review_answer_timestamp": (created + seconds(rng.integers(3600, 2 * 86400, n))).to_numpy(),
    })


def build_new_tables(base: dict[str, pd.DataFrame], n_orders: int, seed: int) -> dict[str, pd.DataFrame]:
    """The new rows of the 5 growing files, keyed by file name, columns in the Kaggle order."""
    rng = np.random.default_rng(seed)
    orders = build_orders(rng, n_orders, last_busy_month(base[ORDERS]))
    items = build_items(rng, base[ITEMS], orders)
    return {
        CUSTOMERS: build_customers(rng, base[CUSTOMERS], orders), ORDERS: orders, ITEMS: items,
        PAYMENTS: build_payments(rng, base[PAYMENTS], items), REVIEWS: build_reviews(rng, orders),
    }


def as_text(value) -> str:
    """A cell as the CSV writes it: dates as `YYYY-MM-DD HH:MM:SS`, a missing value as an empty cell."""
    if not isinstance(value, str) and pd.isna(value):
        return ""
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return pd.Timestamp(value).strftime(DATE_FORMAT)
    return str(value)


def format_field(value: str, quote: bool) -> str:
    if quote or any(char in value for char in ',"\r\n'):
        return '"' + value.replace('"', '""') + '"'
    return value


def format_rows(table: pd.DataFrame, file_name: str, newline: bytes) -> bytes:
    """The rows as the Kaggle file writes them: same quoted columns, same line ending."""
    quoted = [column in QUOTED_COLUMNS[file_name] for column in table.columns]
    lines = [",".join(format_field(as_text(value), quote and as_text(value) != "")
                      for value, quote in zip(row, quoted)) for row in table.itertuples(index=False)]
    return b"".join(line.encode("utf-8") + newline for line in lines)


def line_ending(raw: bytes) -> bytes:
    return b"\r\n" if raw.split(b"\n", 1)[0].endswith(b"\r") else b"\n"


def write_update_folder(base_dir: Path, out_dir: Path, new_tables: dict[str, pd.DataFrame]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in TABLES:
        if name not in new_tables:
            shutil.copyfile(base_dir / name, out_dir / name)
            continue
        raw = (base_dir / name).read_bytes()
        newline = line_ending(raw)
        if not raw.endswith(b"\n"):  # a last line without its line ending would swallow the first new row
            raw += newline
        (out_dir / name).write_bytes(raw + format_rows(new_tables[name], name, newline))


def main(base_dir: Path = ROOT / "kaggle", out_dir: Path = ROOT / "kaggle_update", n_orders: int = 50,
         seed: int = 42) -> int:
    """Write the update folder. Returns the exit code (0 = ok, 1 = failure)."""
    if base_dir.resolve() == out_dir.resolve():
        return _fail("The output folder must not be the base folder: the real files are never changed")
    missing = [name for name in TABLES if not (base_dir / name).exists()]
    if missing:  # checked before writing anything, so a failure never leaves a half-written folder
        return _fail(f"Missing file {base_dir / missing[0]}. Unzip the Kaggle dataset into kaggle/ (README, step 5)")
    new_tables = build_new_tables(read_base(base_dir), n_orders, seed)
    write_update_folder(base_dir, out_dir, new_tables)
    added = ", ".join(f"{len(table)} rows in {name}" for name, table in new_tables.items())
    print(f"{out_dir}: {n_orders} mock orders added ({added})")
    return 0


def _fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", type=Path, default=ROOT / "kaggle", help="folder with the 9 real CSV files")
    parser.add_argument("--out", type=Path, default=ROOT / "kaggle_update", help="folder to write (git-ignored)")
    parser.add_argument("--orders", type=int, default=50, help="number of new orders")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    sys.exit(main(args.base, args.out, args.orders, args.seed))
