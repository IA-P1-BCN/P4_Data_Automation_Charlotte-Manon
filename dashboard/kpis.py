"""KPI calculations on the (filtered) pedidos dataset, as defined in README section 6.

Pure functions with no Streamlit, so they can be tested on their own.
"""

import calendar
from collections.abc import Callable
from dataclasses import dataclass, replace

import pandas as pd

MISSING_VALUE = "—"

SPARSE_EDGE_SHARE = 0.05  # months below this share of the busiest month's orders are too thin to compare or plot
MIN_TREND_MONTHS = 3  # a trend line needs at least this many months
MIN_SHARED_MONTHS = 3  # a change against the previous year needs at least this many months in both years
MIN_HEADLINE_ORDERS = 30  # under this, the headline sentence would rest on too few orders
MIN_SAMPLE_ORDERS = 30  # under this, a figure is flagged as a small sample


@dataclass(frozen=True)
class Kpi:
    label: str
    value: str
    help: str
    trend: tuple[float, ...] | None = None  # one value per month, None when it cannot be drawn
    delta: str | None = None  # change against the previous year, None when it cannot be computed
    delta_color: str = "normal"  # st.metric colour rule: "inverse" when a lower value is better


@dataclass(frozen=True)
class KpiDefinition:
    label: str
    help: str
    measure: Callable[[pd.DataFrame], float]
    format: Callable[[float], str]
    share: bool = False  # a share changes in points, any other figure in relative %
    lower_is_better: bool = False
    monthly: bool = True  # False when the figure means nothing inside one month


@dataclass(frozen=True)
class YearComparison:
    """One year against the previous one, restricted to the months both years have."""

    year: int
    previous_year: int
    months: tuple[int, ...]
    current: pd.DataFrame
    reference: pd.DataFrame


def number(value) -> float:
    """A float for a pandas scalar; NaN for a missing value (pd.NA included)."""
    return float("nan") if pd.isna(value) else float(value)


def format_brl(amount, decimals: int = 2) -> str:
    return MISSING_VALUE if pd.isna(amount) else f"R$ {amount:,.{decimals}f}"


def format_percent(share) -> str:
    return MISSING_VALUE if pd.isna(share) else f"{share * 100:.1f} %"


def format_number(value, unit: str, decimals: int = 1) -> str:
    return MISSING_VALUE if pd.isna(value) else f"{value:,.{decimals}f}{unit}"


# --- Measures: one number from a pedidos selection ----------------------------------------------------


def total_revenue(pedidos: pd.DataFrame) -> float:
    return pedidos["payment_total"].sum()


def order_count(pedidos: pd.DataFrame) -> int:
    return len(pedidos)


def average_ticket(pedidos: pd.DataFrame) -> float:
    """Revenue per order that has a payment: an empty payment_total (no payment row) is not in the mean."""
    return pedidos["payment_total"].mean()


def late_share(pedidos: pd.DataFrame) -> float:
    return pedidos["is_late"].mean()


def average_delivery_days(pedidos: pd.DataFrame) -> float:
    return pedidos["delivery_days"].mean()


def average_review_score(pedidos: pd.DataFrame) -> float:
    return pedidos["review_score"].mean()


def unique_customers(pedidos: pd.DataFrame) -> int:
    return pedidos["customer_unique_id"].nunique()


def repeat_share(pedidos: pd.DataFrame) -> float:
    orders_per_customer = pedidos["customer_unique_id"].value_counts()
    return (orders_per_customer >= 2).mean() if len(orders_per_customer) else float("nan")


def format_count(count) -> str:
    return MISSING_VALUE if pd.isna(count) else f"{int(count):,}"


REVENUE = KpiDefinition(
    "Total revenue", "Sum of payment_total: everything customers paid for these orders.",
    total_revenue, lambda amount: format_brl(amount, decimals=0),
)
REQUIRED_DEFINITIONS = (
    REVENUE,
    KpiDefinition("Orders", "Number of orders, whatever their status.", order_count, format_count),
    KpiDefinition("Average ticket", "Total revenue / number of paid orders (orders with no payment are left out).",
                  average_ticket, format_brl),
    KpiDefinition("Late deliveries", "Share of delivered orders that arrived after the estimated date.",
                  late_share, format_percent,
                  share=True, lower_is_better=True),
)
SERVICE_DEFINITIONS = (
    KpiDefinition("Average delivery time", "Mean days from purchase to delivery, over delivered orders.",
                  average_delivery_days, lambda days: format_number(days, " days"), lower_is_better=True),
    KpiDefinition("Average review score", "Mean review score, over orders that have a review.",
                  average_review_score, lambda score: format_number(score, " / 5", decimals=2)),
    KpiDefinition("Unique customers", "Distinct real customers (customer_unique_id).",
                  unique_customers, format_count),
    KpiDefinition("Repeat customers",
                  "Customers with 2 or more orders / unique customers, within the selection.",
                  repeat_share, format_percent, share=True, monthly=False),
)


def required_kpis(pedidos: pd.DataFrame, comparison: YearComparison | None = None,
                  with_trend: bool = False) -> list[Kpi]:
    return [kpi_for(definition, pedidos, comparison, with_trend) for definition in REQUIRED_DEFINITIONS]


def customer_and_service_kpis(pedidos: pd.DataFrame, comparison: YearComparison | None = None,
                              with_trend: bool = False) -> list[Kpi]:
    return [kpi_for(definition, pedidos, comparison, with_trend) for definition in SERVICE_DEFINITIONS]


def kpi_for(definition: KpiDefinition, pedidos: pd.DataFrame, comparison: YearComparison | None = None,
            with_trend: bool = False) -> Kpi:
    kpi = Kpi(definition.label, definition.format(definition.measure(pedidos)), definition.help)
    if with_trend:
        kpi = replace(kpi, trend=monthly_values(definition, pedidos))
    change = change_against_previous_year(definition, comparison)
    if change is None:
        return kpi
    return replace(
        kpi, delta=format_change(change, definition.share),
        delta_color="inverse" if definition.lower_is_better else "normal",
        help=f"{definition.help} Change against {comparison.previous_year}, on {month_names(comparison.months)} "
             f"only (the months both years have).",
    )


# --- Monthly trend ---------------------------------------------------------------------------------------


def month_key(pedidos: pd.DataFrame) -> pd.Series:
    return pedidos["purchase_year"].astype(int) * 100 + pedidos["purchase_month"].astype(int)


def monthly_values(definition: KpiDefinition, pedidos: pd.DataFrame) -> tuple[float, ...] | None:
    """The figure month by month, without the sparse edge months; None when under MIN_TREND_MONTHS remain."""
    if not definition.monthly or pedidos.empty:
        return None
    key = month_key(pedidos)
    orders = key.value_counts().sort_index()
    dense = (orders >= SPARSE_EDGE_SHARE * orders.max()).to_numpy()
    if not dense.any():
        return None
    first, last = dense.argmax(), len(dense) - 1 - dense[::-1].argmax()
    shown = set(orders.index[first:last + 1])
    values = [number(definition.measure(group)) for month, group in pedidos.groupby(key) if month in shown]
    values = tuple(value for value in values if not pd.isna(value))  # a month without the figure is dropped
    return values if len(values) >= MIN_TREND_MONTHS else None


# --- Change against the previous year ------------------------------------------------------------------------


def solid_months(pedidos: pd.DataFrame) -> set[int]:
    """Months of one year with enough orders to compare (not the thin edge months of the dataset)."""
    orders = pedidos["purchase_month"].astype(int).value_counts()
    return set(orders[orders >= SPARSE_EDGE_SHARE * orders.max()].index) if len(orders) else set()


def year_comparison(pedidos: pd.DataFrame, years: list[int]) -> YearComparison | None:
    """The selected year against the one before, on the months both have; None when it would mislead.

    Only with exactly one selected year. The first and last years of the Olist data are partial, so comparing
    whole years would be wrong; and under MIN_SHARED_MONTHS shared months the change is noise.
    """
    if len(years) != 1:
        return None
    year = int(years[0])
    current = pedidos[pedidos["purchase_year"] == year]
    reference = pedidos[pedidos["purchase_year"] == year - 1]
    shared = solid_months(current) & solid_months(reference)
    if len(shared) < MIN_SHARED_MONTHS:
        return None
    return YearComparison(
        year=year, previous_year=year - 1, months=tuple(sorted(shared)),
        current=current[current["purchase_month"].isin(shared)],
        reference=reference[reference["purchase_month"].isin(shared)],
    )


def change_against_previous_year(definition: KpiDefinition, comparison: YearComparison | None) -> float | None:
    """Relative change, or the difference in share points; None when either figure is missing or the base is 0."""
    if comparison is None:
        return None
    current = number(definition.measure(comparison.current))
    reference = number(definition.measure(comparison.reference))
    if pd.isna(current) or pd.isna(reference):
        return None
    if definition.share:
        return current - reference
    return current / reference - 1 if reference else None


def format_change(change: float, share: bool) -> str:
    return f"{change * 100:+.1f} pts" if share else f"{change * 100:+.1f} %"


def month_names(months: tuple[int, ...]) -> str:
    names = [calendar.month_abbr[month] for month in months]
    contiguous = months[-1] - months[0] + 1 == len(months)
    return f"{names[0]}–{names[-1]}" if contiguous else ", ".join(names)


def comparison_note(comparison: YearComparison | None) -> str | None:
    """The line under the key figures that says what the changes are computed on; None without a change."""
    if comparison is None:
        return None
    return (f"Changes compare {comparison.year} with {comparison.previous_year} on {month_names(comparison.months)} "
            f"only, the months both years have. The values on the cards cover the whole selection.")


# --- Headline sentence ------------------------------------------------------------------------------------


def headline(pedidos: pd.DataFrame, comparison: YearComparison | None = None) -> str | None:
    """One sentence on revenue and late deliveries, built from the selection; None when it would be empty."""
    late = number(late_share(pedidos))
    if len(pedidos) < MIN_HEADLINE_ORDERS or late != late:
        return None
    late_part = f"{format_percent(late)} of delivered orders arrive late."
    revenue_change = change_against_previous_year(REVENUE, comparison)
    if revenue_change is None:
        revenue = format_brl(total_revenue(pedidos), decimals=0)
        return f"{revenue} of revenue from {len(pedidos):,} orders, and {late_part}"
    direction = "up" if revenue_change >= 0 else "down"
    return (f"Revenue is {direction} {abs(revenue_change) * 100:.1f} % on {comparison.previous_year} "
            f"over the same months, and {late_part}")


def headline_fallback(pedidos: pd.DataFrame) -> str:
    """The sentence shown in place of the headline when `headline` returns None, saying why."""
    if len(pedidos) < MIN_HEADLINE_ORDERS:
        return (f"Only {len(pedidos):,} {'order' if len(pedidos) == 1 else 'orders'} in this selection: "
                f"too few for a headline (at least {MIN_HEADLINE_ORDERS}).")
    return "No delivered order in this selection, so there is no late-delivery headline."


def small_sample_note(order_count: int) -> str | None:
    """Warning shown with the figures when the selection is small; None otherwise."""
    if order_count >= MIN_SAMPLE_ORDERS:
        return None
    return (f"Small sample ({order_count:,} orders, under {MIN_SAMPLE_ORDERS}): "
            "averages and shares can swing a lot, read them as indicative.")


# --- Seller KPIs (follow the filters) -----------------------------------------------------------------------

TOP_SELLERS_KPI = 10


def seller_kpis(catalogo: pd.DataFrame) -> list[Kpi]:
    """Seller KPIs of README section 6, from the (filtered) sold items so they follow the year and state filters.

    `vendedores.csv` has no year or state, but `catalogo_productos.csv` has both and its item prices add up to the
    same seller revenue (grain check 8): with no filter the figures are the ones of `vendedores.csv`.
    """
    revenue_by_seller = catalogo.groupby("seller_id")["price"].sum()
    total_revenue_sellers = revenue_by_seller.sum()
    top_revenue = revenue_by_seller.nlargest(TOP_SELLERS_KPI).sum()
    return [
        Kpi("Active sellers", f"{len(revenue_by_seller):,}", "Sellers with at least one item sold in the selection."),
        Kpi("Average revenue per seller", format_brl(revenue_by_seller.mean(), decimals=0),
            "Mean of seller revenue (sum of item prices) in the selection."),
        Kpi(f"Top-{TOP_SELLERS_KPI} sellers revenue share",
            format_percent(top_revenue / total_revenue_sellers if total_revenue_sellers else None),
            f"Revenue of the {TOP_SELLERS_KPI} best sellers / total seller revenue, in the selection."),
    ]
