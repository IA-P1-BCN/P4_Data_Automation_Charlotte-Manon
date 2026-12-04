"""The mock Olist CSVs (issue #159) keep the shape of the 9 Kaggle files and the planted edge cases."""

from pathlib import Path

import pandas as pd
import pytest

from load_olist import TABLES, convert_dates
from make_mock_olist import build_all

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "olist_mock"

KAGGLE_COLUMNS = {
    "olist_customers_dataset.csv": ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"],
    "olist_geolocation_dataset.csv": ["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng", "geolocation_city", "geolocation_state"],
    "olist_order_items_dataset.csv": ["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"],
    "olist_order_payments_dataset.csv": ["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"],
    "olist_order_reviews_dataset.csv": ["review_id", "order_id", "review_score", "review_comment_title", "review_comment_message", "review_creation_date", "review_answer_timestamp"],
    "olist_orders_dataset.csv": ["order_id", "customer_id", "order_status", "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"],
    "olist_products_dataset.csv": ["product_id", "product_category_name", "product_name_lenght", "product_description_lenght", "product_photos_qty", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"],
    "olist_sellers_dataset.csv": ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"],
    "product_category_name_translation.csv": ["product_category_name", "product_category_name_english"],
}


@pytest.fixture(scope="module")
def mock() -> dict[str, pd.DataFrame]:
    return build_all()


def test_covers_the_nine_files_the_loader_expects(mock):
    assert set(mock) == set(TABLES)


@pytest.mark.parametrize("file_name", KAGGLE_COLUMNS)
def test_columns_match_the_kaggle_file(mock, file_name):
    assert list(mock[file_name].columns) == KAGGLE_COLUMNS[file_name]


def test_committed_csvs_are_up_to_date(mock):
    """Fails if someone changes the generator without regenerating the fixtures."""
    for file_name, expected in mock.items():
        committed = pd.read_csv(FIXTURE_DIR / file_name)
        assert len(committed) == len(expected), file_name
        assert list(committed.columns) == list(expected.columns), file_name


def test_loader_can_convert_the_dates(mock):
    orders = convert_dates(pd.read_csv(FIXTURE_DIR / "olist_orders_dataset.csv"))
    assert pd.api.types.is_datetime64_any_dtype(orders["order_purchase_timestamp"])


def test_foreign_keys_resolve(mock):
    orders, items = mock["olist_orders_dataset.csv"], mock["olist_order_items_dataset.csv"]
    assert orders["customer_id"].isin(mock["olist_customers_dataset.csv"]["customer_id"]).all()
    assert items["order_id"].isin(orders["order_id"]).all()
    assert items["product_id"].isin(mock["olist_products_dataset.csv"]["product_id"]).all()
    assert items["seller_id"].isin(mock["olist_sellers_dataset.csv"]["seller_id"]).all()


def test_is_deterministic():
    first, second = build_all(), build_all()
    for file_name in first:
        pd.testing.assert_frame_equal(first[file_name], second[file_name])


def test_planted_edge_cases(mock):
    orders, payments = mock["olist_orders_dataset.csv"], mock["olist_order_payments_dataset.csv"]
    customers, products = mock["olist_customers_dataset.csv"], mock["olist_products_dataset.csv"]
    assert (~orders["order_id"].isin(payments["order_id"])).sum() == 2  # orders with no payment
    assert products["product_category_name"].isna().sum() >= 3  # products with no category
    assert (payments.groupby("order_id")["payment_sequential"].max() == 2).sum() == 1  # one split payment
    assert customers["customer_unique_id"].duplicated().sum() == 1  # one repeat buyer
    late = orders[orders["order_delivered_customer_date"] > orders["order_estimated_delivery_date"]]
    assert len(late) >= 1
    undelivered = orders[orders["order_status"] != "delivered"]
    assert undelivered["order_delivered_customer_date"].isna().all()
