"""Mock orders added on top of the real Kaggle CSV files (#176), tested on a tiny fake base folder."""

import make_mock_orders as mock
import pandas as pd
import pytest

from load_olist import TABLES, convert_dates

UNTOUCHED_FILES = [
    "olist_geolocation_dataset.csv", "olist_products_dataset.csv", "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]
GROWING_FILES = [
    "olist_customers_dataset.csv", "olist_orders_dataset.csv", "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv", "olist_order_reviews_dataset.csv",
]

# Same layout as the Kaggle files: which columns are quoted, and the \r\n of the reviews file.
BASE_FILES = {
    "olist_customers_dataset.csv": (
        '"customer_id","customer_unique_id","customer_zip_code_prefix","customer_city","customer_state"\n'
        '"c1","u1","14409",franca,SP\n"c2","u2","01037",sao paulo,SP\n"c3","u3","20040",rio de janeiro,RJ\n'
        '"c4","u3","20040",rio de janeiro,RJ\n'),
    "olist_geolocation_dataset.csv": (
        '"geolocation_zip_code_prefix","geolocation_lat","geolocation_lng","geolocation_city","geolocation_state"\n'
        '"01037",-23.5,-46.6,sao paulo,SP\n'),
    "olist_order_items_dataset.csv": (
        '"order_id","order_item_id","product_id","seller_id","shipping_limit_date","price","freight_value"\n'
        '"o1",1,"p1","s1",2018-07-05 10:00:00,58.90,13.29\n"o2",1,"p2","s2",2018-08-05 10:00:00,120.00,20.00\n'
        '"o3",1,"p1","s2",2018-08-06 10:00:00,30.50,10.00\n'),
    "olist_order_payments_dataset.csv": (
        'order_id,payment_sequential,payment_type,payment_installments,payment_value\n'
        'o1,1,credit_card,8,72.19\no2,1,boleto,1,140.00\no3,1,credit_card,2,40.50\n'),
    "olist_order_reviews_dataset.csv": (
        '"review_id","order_id","review_score","review_comment_title","review_comment_message",'
        '"review_creation_date","review_answer_timestamp"\r\n'
        '"r1","o1",4,,,2018-07-20 00:00:00,2018-07-20 21:46:59\r\n'),
    "olist_orders_dataset.csv": (
        'order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,'
        'order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date\n'
        'o1,"c1",delivered,2018-07-04 09:00:00,2018-07-04 10:00:00,2018-07-06 10:00:00,2018-07-18 10:00:00,'
        '2018-07-25 00:00:00\n'
        'o2,"c2",delivered,2018-08-04 09:00:00,2018-08-04 10:00:00,2018-08-06 10:00:00,2018-08-18 10:00:00,'
        '2018-08-25 00:00:00\n'
        'o3,"c3",delivered,2018-08-05 09:00:00,2018-08-05 10:00:00,2018-08-07 10:00:00,2018-08-19 10:00:00,'
        '2018-08-26 00:00:00\n'
        'o4,"c4",delivered,2018-08-06 09:00:00,2018-08-06 10:00:00,2018-08-08 10:00:00,2018-08-20 10:00:00,'
        '2018-08-27 00:00:00\n'
        'o5,"c4",shipped,2018-09-01 09:00:00,2018-09-01 10:00:00,2018-09-02 10:00:00,,2018-09-20 00:00:00\n'),
    "olist_products_dataset.csv": (
        '"product_id","product_category_name","product_name_lenght","product_description_lenght",'
        '"product_photos_qty","product_weight_g","product_length_cm","product_height_cm","product_width_cm"\n'
        '"p1",perfumaria,40,287,1,225,16,10,14\n"p2",beleza_saude,50,300,2,500,20,10,15\n'),
    "olist_sellers_dataset.csv": (
        '"seller_id","seller_zip_code_prefix","seller_city","seller_state"\n"s1","13023",campinas,SP\n'
        '"s2","01037",sao paulo,SP\n'),
    "product_category_name_translation.csv": (
        'product_category_name,product_category_name_english\nperfumaria,perfumery\nbeleza_saude,health_beauty\n'),
}
N_ORDERS = 50


def write_base(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in BASE_FILES.items():
        (folder / name).write_bytes(text.encode())  # bytes: keeps the \r\n of the reviews file
    return folder


@pytest.fixture(scope="module")
def folders(tmp_path_factory):
    root = tmp_path_factory.mktemp("mock_orders")
    base, update = write_base(root / "kaggle"), root / "kaggle_update"
    assert mock.main(base, update, N_ORDERS, seed=42) == 0
    return base, update


def read(folder, name) -> pd.DataFrame:
    return pd.read_csv(folder / name, dtype=str, keep_default_na=False)


def new_rows(folders, name) -> pd.DataFrame:
    base, update = folders
    return read(update, name).iloc[len(read(base, name)):]


def test_the_update_folder_has_the_9_files_of_the_loader(folders):
    _, update = folders
    assert sorted(path.name for path in update.iterdir()) == sorted(TABLES)


@pytest.mark.parametrize("name", UNTOUCHED_FILES)
def test_files_without_new_rows_are_copied_byte_for_byte(folders, name):
    base, update = folders
    assert (update / name).read_bytes() == (base / name).read_bytes()


@pytest.mark.parametrize("name", GROWING_FILES)
def test_real_rows_are_kept_as_they_are_and_new_rows_come_after(folders, name):
    base, update = folders
    original = (base / name).read_bytes()
    assert (update / name).read_bytes().startswith(original)
    assert len((update / name).read_bytes()) > len(original)
    assert list(read(update, name).columns) == list(read(base, name).columns)


def test_the_new_rows_follow_the_line_ending_of_each_file(folders):
    _, update = folders
    assert b"\r\n" in (update / "olist_order_reviews_dataset.csv").read_bytes().split(b"mock-review")[1]
    assert b"\r" not in (update / "olist_orders_dataset.csv").read_bytes()


def test_the_new_rows_use_the_quoting_of_the_kaggle_files(folders):
    _, update = folders
    last_order_line = (update / "olist_orders_dataset.csv").read_text().splitlines()[-1]
    assert last_order_line.startswith("mock-order-")  # the order_id is not quoted in the Kaggle file
    assert ',"mock-customer-' in last_order_line  # the customer_id is quoted


def test_about_50_new_orders_each_with_a_new_customer(folders):
    orders, customers = new_rows(folders, "olist_orders_dataset.csv"), new_rows(folders, "olist_customers_dataset.csv")
    assert len(orders) == N_ORDERS and len(customers) == N_ORDERS
    assert orders["order_id"].str.startswith("mock-").all() and orders["order_id"].is_unique
    assert set(orders["customer_id"]) == set(customers["customer_id"])


def test_items_point_to_real_orders_products_and_sellers(folders):
    base, _ = folders
    items = new_rows(folders, "olist_order_items_dataset.csv")
    orders = new_rows(folders, "olist_orders_dataset.csv")
    assert items["order_id"].isin(orders["order_id"]).all() and set(orders["order_id"]) == set(items["order_id"])
    assert items["product_id"].isin(read(base, "olist_products_dataset.csv")["product_id"]).all()
    assert items["seller_id"].isin(read(base, "olist_sellers_dataset.csv")["seller_id"]).all()
    assert not items.duplicated(["order_id", "order_item_id"]).any()


def test_every_new_order_is_paid_and_the_payments_add_up_to_the_items(folders):
    items, payments = new_rows(folders, mock.ITEMS), new_rows(folders, mock.PAYMENTS)
    price_and_freight = items["price"].astype(float) + items["freight_value"].astype(float)
    due = price_and_freight.groupby(items["order_id"]).sum().round(2)
    paid = payments["payment_value"].astype(float).groupby(payments["order_id"]).sum().round(2)
    pd.testing.assert_series_equal(due.sort_index(), paid.sort_index(), check_names=False)


def test_orders_are_dated_in_the_last_busy_month_of_the_base(folders):
    purchases = pd.to_datetime(new_rows(folders, "olist_orders_dataset.csv")["order_purchase_timestamp"])
    assert set(purchases.dt.strftime("%Y-%m")) == {"2018-08"}  # September has 1 order in the base: a sparse edge


def test_delivery_dates_follow_the_status(folders):
    orders = new_rows(folders, "olist_orders_dataset.csv")
    delivered = orders["order_status"] == "delivered"
    assert (orders.loc[delivered, "order_delivered_customer_date"] != "").all()
    assert (orders.loc[~delivered, "order_delivered_customer_date"] == "").all()
    assert {"delivered", "shipped", "canceled", "processing"} <= set(orders["order_status"])


def test_the_planted_edge_cases_are_there(folders):
    base, _ = folders
    orders, payments = new_rows(folders, mock.ORDERS), new_rows(folders, mock.PAYMENTS)
    customers, reviews = new_rows(folders, mock.CUSTOMERS), new_rows(folders, mock.REVIEWS)
    late = orders[orders["order_delivered_customer_date"] > orders["order_estimated_delivery_date"]]
    assert 1 <= len(late) <= 5
    assert (payments.groupby("order_id").size() == 2).sum() >= 1  # paid in two parts
    real_people = read(base, mock.CUSTOMERS)["customer_unique_id"]
    assert customers["customer_unique_id"].isin(real_people).any()  # a repeat buyer
    assert reviews["order_id"].isin(orders.loc[orders["order_status"] == "delivered", "order_id"]).all()
    assert (reviews["review_comment_message"] == "").any()  # reviews without comment


def test_the_dates_can_be_loaded_like_the_real_files(folders):
    _, update = folders
    orders = convert_dates(pd.read_csv(update / "olist_orders_dataset.csv"))
    assert pd.api.types.is_datetime64_any_dtype(orders["order_purchase_timestamp"])


def test_same_seed_gives_the_same_files(folders, tmp_path):
    base, update = folders
    assert mock.main(base, tmp_path / "again", N_ORDERS, seed=42) == 0
    for name in TABLES:
        assert (tmp_path / "again" / name).read_bytes() == (update / name).read_bytes()


def test_a_missing_base_file_gives_one_error_line_and_exit_1(tmp_path, capsys):
    base = write_base(tmp_path / "kaggle")
    (base / "olist_orders_dataset.csv").unlink()

    assert mock.main(base, tmp_path / "out", N_ORDERS, seed=42) == 1

    err = capsys.readouterr().err
    assert err.startswith("ERROR:") and "olist_orders_dataset.csv" in err and len(err.strip().splitlines()) == 1
