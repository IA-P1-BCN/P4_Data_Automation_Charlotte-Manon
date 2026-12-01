"""KPI calculations on the (filtered) pedidos dataset, as defined in README section 6.

Pure functions with no Streamlit, so they can be tested on their own.
"""

from dataclasses import dataclass

import pandas as pd

MISSING_VALUE = "—"


@dataclass(frozen=True)
class Kpi:
    label: str
    value: str
    help: str


def required_kpis(pedidos: pd.DataFrame) -> list[Kpi]:
    revenue = pedidos["payment_total"].sum()
    orders = len(pedidos)
    return [
        Kpi("Total revenue", format_brl(revenue, decimals=0),
            "Sum of payment_total: everything customers paid for these orders."),
        Kpi("Orders", f"{orders:,}", "Number of orders, whatever their status."),
        Kpi("Average ticket", format_brl(revenue / orders if orders else None),
            "Total revenue / number of orders."),
        Kpi("Late deliveries", format_percent(pedidos["is_late"].mean()),
            "Share of delivered orders that arrived after the estimated date."),
    ]


def customer_and_service_kpis(pedidos: pd.DataFrame) -> list[Kpi]:
    orders_per_customer = pedidos["customer_unique_id"].value_counts()
    repeat_share = (orders_per_customer >= 2).mean() if len(orders_per_customer) else None
    return [
        Kpi("Average delivery time", format_number(pedidos["delivery_days"].mean(), " days"),
            "Mean days from purchase to delivery, over delivered orders."),
        Kpi("Average review score", format_number(pedidos["review_score"].mean(), " / 5", decimals=2),
            "Mean review score, over orders that have a review."),
        Kpi("Unique customers", f"{len(orders_per_customer):,}",
            "Distinct real customers (customer_unique_id)."),
        Kpi("Repeat customers", format_percent(repeat_share),
            "Customers with 2 or more orders / unique customers, within the selection."),
    ]


def format_brl(amount, decimals: int = 2) -> str:
    return MISSING_VALUE if pd.isna(amount) else f"R$ {amount:,.{decimals}f}"


def format_percent(share) -> str:
    return MISSING_VALUE if pd.isna(share) else f"{share * 100:.1f} %"


def format_number(value, unit: str, decimals: int = 1) -> str:
    return MISSING_VALUE if pd.isna(value) else f"{value:,.{decimals}f}{unit}"
