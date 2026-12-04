"""Summary table of the filtered orders, and its CSV export.

Pure functions with no Streamlit, so they can be tested on their own.
"""

import pandas as pd

SUMMARY_COLUMNS = {
    "customer_state": "State",
    "orders": "Orders",
    "revenue": "Revenue (R$)",
    "average_ticket": "Average ticket (R$)",
    "late_share": "Late deliveries (%)",
    "avg_delivery_days": "Avg delivery (days)",
    "avg_review_score": "Avg review (/5)",
}


def state_summary(pedidos: pd.DataFrame) -> pd.DataFrame:
    """One row per customer state with numeric columns (so the table sorts correctly), highest revenue first.

    Same rules as the KPIs: revenue sums payment_total of every status, the average ticket skips the orders with
    no payment, late deliveries are the share of delivered orders, delivery time and review score ignore orders
    without a value.
    """
    summary = (
        pedidos.groupby("customer_state")
        # size counts every order, empty payment_total included: never switch it to count. mean skips the empty ones.
        .agg(orders=("payment_total", "size"), revenue=("payment_total", "sum"),
             average_ticket=("payment_total", "mean"), late_share=("is_late", "mean"),
             avg_delivery_days=("delivery_days", "mean"), avg_review_score=("review_score", "mean"))
        .sort_values("revenue", ascending=False, kind="stable")
    )
    summary["late_share"] = summary["late_share"] * 100
    return summary.reset_index().rename(columns=SUMMARY_COLUMNS)[list(SUMMARY_COLUMNS.values())]


def to_csv_bytes(table: pd.DataFrame) -> bytes:
    """UTF-8 CSV without the index, ready for st.download_button."""
    return table.to_csv(index=False).encode("utf-8")
