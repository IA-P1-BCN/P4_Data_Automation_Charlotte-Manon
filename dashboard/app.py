"""Olist dashboard: reads the 3 contract CSVs from output/ (README section 5)."""

from pathlib import Path

import pandas as pd
import streamlit as st

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"

# Contract types (README section 5). Nullable integers use pandas "Int64".
CSV_DTYPES = {
    "pedidos": {
        "order_id": "string", "customer_unique_id": "string", "customer_state": "string",
        "purchase_year": "Int64", "purchase_month": "Int64", "order_status": "string",
        "payment_total": "float64", "delivery_days": "Int64", "is_late": "Int64",
        "review_score": "float64",
    },
    "vendedores": {
        "seller_id": "string", "seller_state": "string", "n_orders": "Int64",
        "n_items": "Int64", "revenue": "float64", "avg_review_score": "float64",
    },
    "catalogo_productos": {
        "order_id": "string", "order_item_id": "Int64", "category_en": "string",
        "seller_id": "string", "price": "float64", "freight_value": "float64",
        "purchase_year": "Int64", "customer_state": "string",
    },
}
DATE_COLUMNS = {"pedidos": ["purchase_date"]}

ETL_COMMAND = "docker compose run --rm etl"
MOCK_COMMAND = (
    "docker compose run --rm --no-deps -v ./dashboard:/app/dashboard etl "
    "python dashboard/mock_data.py"
)

AXIS_SECTIONS = [
    ("Customers and purchase patterns", "T27"),
    ("Revenue by state", "T28"),
    ("Orders and revenue over time", "T29"),
    ("Top sellers and categories", "T30"),
]


def main() -> None:
    st.set_page_config(page_title="Olist dashboard", page_icon="📦", layout="wide")
    st.title("Olist marketplace dashboard")
    missing = missing_csv_names()
    if missing:
        show_missing_data(missing)
        st.stop()
    datasets = {name: load_csv(name, csv_path(name).stat().st_mtime) for name in CSV_DTYPES}
    if is_mock_data(datasets["pedidos"]):
        st.warning("**Mock data.** These figures are invented for development; "
                   "they are replaced when the ETL writes the real CSVs.", icon="⚠️")
    render_kpis()
    render_axis_sections()


def csv_path(name: str) -> Path:
    return OUTPUT_DIR / f"{name}.csv"


def missing_csv_names() -> list[str]:
    return [name for name in CSV_DTYPES if not csv_path(name).exists()]


@st.cache_data
def load_csv(name: str, modified_time: float) -> pd.DataFrame:
    """Read one contract CSV. `modified_time` is part of the cache key, so a rewritten file is re-read."""
    return pd.read_csv(csv_path(name), dtype=CSV_DTYPES[name], parse_dates=DATE_COLUMNS.get(name, False))


def is_mock_data(pedidos: pd.DataFrame) -> bool:
    return pedidos["order_id"].str.startswith("mock-").any()


def show_missing_data(missing: list[str]) -> None:
    files = ", ".join(f"`{name}.csv`" for name in missing)
    st.info(f"No data yet: {files} missing from `output/`.")
    st.markdown("Generate the real files with the ETL:")
    st.code(ETL_COMMAND, language="bash")
    st.markdown("Or, to work on the dashboard without MySQL, generate mock files:")
    st.code(MOCK_COMMAND, language="bash")


def render_kpis() -> None:
    st.subheader("Key figures")
    st.caption("KPIs arrive with T26.")


def render_axis_sections() -> None:
    for title, task in AXIS_SECTIONS:
        st.subheader(title)
        st.caption(f"Chart arrives with {task}.")


main()
