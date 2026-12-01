"""Chart data and figures for the dashboard's analysis axes.

Pure functions with no Streamlit, so they can be tested on their own.
"""

import pandas as pd
import plotly.graph_objects as go

from kpis import format_brl, format_percent

ONE_TIME = "One-time"
REPEAT = "Repeat"
SEGMENTS = (ONE_TIME, REPEAT)

# dataviz reference categorical slots 1 (blue) and 2 (orange), validated for each theme (see T27 design.md).
SERIES_COLORS = {
    "light": {"customers": "#257de0", "revenue": "#f47230"},
    "dark": {"customers": "#338ced", "revenue": "#e76624"},
}


def customer_segments(pedidos: pd.DataFrame) -> pd.DataFrame:
    """One row per segment (one-time, repeat): customers, revenue, their shares and revenue per customer.

    A repeat customer has 2 or more orders within `pedidos`, the rule of the "Repeat customers" KPI.
    """
    per_customer = pedidos.groupby("customer_unique_id").agg(
        orders=("payment_total", "size"), revenue=("payment_total", "sum"),
    )
    segment = per_customer["orders"].ge(2).map({False: ONE_TIME, True: REPEAT})
    segments = (
        per_customer.groupby(segment)
        .agg(customers=("orders", "size"), revenue=("revenue", "sum"))
        .reindex(SEGMENTS, fill_value=0)
    )
    segments["customer_share"] = segments["customers"] / segments["customers"].sum()
    segments["revenue_share"] = segments["revenue"] / segments["revenue"].sum()
    segments["revenue_per_customer"] = segments["revenue"] / segments["customers"].where(segments["customers"] > 0)
    return segments


def customer_headline(segments: pd.DataFrame) -> tuple[str, str | None]:
    """Title and subtitle stating the insight for the current selection."""
    repeat, one_time = segments.loc[REPEAT], segments.loc[ONE_TIME]
    if repeat["customers"] == 0:
        return "No repeat customer in this selection", None
    connector = "but" if repeat["revenue_share"] >= repeat["customer_share"] else "and only"
    title = (f"Repeat customers are {format_percent(repeat['customer_share'])} of buyers "
             f"{connector} {format_percent(repeat['revenue_share'])} of revenue")
    subtitle = (f"Each spends {format_brl(repeat['revenue_per_customer'], decimals=0)} on average, "
                f"vs {format_brl(one_time['revenue_per_customer'], decimals=0)} for a one-time customer")
    return title, subtitle


def customer_segments_figure(segments: pd.DataFrame, theme: str = "light") -> go.Figure:
    colors = SERIES_COLORS.get(theme, SERIES_COLORS["light"])
    title, subtitle = customer_headline(segments)
    # Plotly stacks horizontal grouped bars bottom-up, so revenue is added first to sit below customers.
    figure = go.Figure([
        share_bar(segments, "revenue_share", "Share of revenue", colors["revenue"],
                  [format_brl(amount, decimals=0) for amount in segments["revenue"]], "Revenue"),
        share_bar(segments, "customer_share", "Share of customers", colors["customers"],
                  [f"{count:,}" for count in segments["customers"]], "Customers"),
    ])
    figure.update_layout(
        title={"text": title, "subtitle": {"text": subtitle or ""}},
        barmode="group", bargap=0.35, bargroupgap=0.08, barcornerradius=4,
        legend={"orientation": "h", "traceorder": "reversed", "y": -0.25},
        margin={"t": 90},
    )
    figure.update_xaxes(title_text="Share of total (%)", range=[0, 112], tickvals=[0, 25, 50, 75, 100],
                        ticksuffix=" %")
    figure.update_yaxes(categoryorder="array", categoryarray=list(reversed(SEGMENTS)))
    return figure


def share_bar(segments: pd.DataFrame, share_column: str, name: str, color: str,
              absolute_values: list[str], absolute_label: str) -> go.Bar:
    return go.Bar(
        y=list(segments.index), x=segments[share_column] * 100, name=name, orientation="h",
        marker_color=color, texttemplate="%{x:.1f} %", textposition="outside", cliponaxis=False,
        customdata=absolute_values,
        hovertemplate=f"<b>%{{y}}</b><br>{name}: %{{x:.1f}} %<br>{absolute_label}: %{{customdata}}<extra></extra>",
    )


def customer_segments_table(segments: pd.DataFrame) -> pd.DataFrame:
    """The figures behind the chart, formatted like the chart and the KPIs."""
    return pd.DataFrame({
        "Customers": [f"{count:,}" for count in segments["customers"]],
        "Share of customers": segments["customer_share"].map(format_percent),
        "Revenue": segments["revenue"].map(lambda amount: format_brl(amount, decimals=0)),
        "Share of revenue": segments["revenue_share"].map(format_percent),
        "Revenue per customer": segments["revenue_per_customer"].map(lambda amount: format_brl(amount, decimals=0)),
    }, index=pd.Index(segments.index, name="Segment"))
