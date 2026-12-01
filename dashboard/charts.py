"""Chart data and figures for the dashboard's analysis axes.

Pure functions with no Streamlit, so they can be tested on their own.
"""

import pandas as pd
import plotly.graph_objects as go

from kpis import format_brl, format_percent

# dataviz reference categorical slots 1 (blue) and 2 (orange), validated for each theme (see T27 design.md).
SERIES_COLORS = {
    "light": {"customers": "#257de0", "revenue": "#f47230"},
    "dark": {"customers": "#338ced", "revenue": "#e76624"},
}
# Emphasis form: the accent is categorical slot 1, the context grey clears 3:1 on the surface (see T28 design.md).
EMPHASIS_COLORS = {
    "light": {"accent": "#257de0", "context": "#8c8c8c"},
    "dark": {"accent": "#338ced", "context": "#6b6b6b"},
}

STATE_NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso",
    "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo",
    "SE": "Sergipe", "TO": "Tocantins",
}


def format_amount(amount) -> str:
    return format_brl(amount, decimals=0)


def format_count(count) -> str:
    return f"{count:,}"


def colors_for(palette: dict[str, dict[str, str]], theme: str) -> dict[str, str]:
    return palette.get(theme, palette["light"])


# --- Customers axis (T27) ----------------------------------------------------------------------------

ONE_TIME = "One-time"
REPEAT = "Repeat"
SEGMENTS = (ONE_TIME, REPEAT)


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
    subtitle = (f"Each spends {format_amount(repeat['revenue_per_customer'])} on average, "
                f"vs {format_amount(one_time['revenue_per_customer'])} for a one-time customer")
    return title, subtitle


def customer_segments_figure(segments: pd.DataFrame, theme: str = "light") -> go.Figure:
    colors = colors_for(SERIES_COLORS, theme)
    title, subtitle = customer_headline(segments)
    # Plotly stacks horizontal grouped bars bottom-up, so revenue is added first to sit below customers.
    figure = go.Figure([
        share_bar(segments, "revenue_share", "Share of revenue", colors["revenue"],
                  segments["revenue"].map(format_amount), "Revenue"),
        share_bar(segments, "customer_share", "Share of customers", colors["customers"],
                  segments["customers"].map(format_count), "Customers"),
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
              absolute_values: pd.Series, absolute_label: str) -> go.Bar:
    return go.Bar(
        y=list(segments.index), x=segments[share_column] * 100, name=name, orientation="h",
        marker_color=color, texttemplate="%{x:.1f} %", textposition="outside", cliponaxis=False,
        customdata=list(absolute_values),
        hovertemplate=f"<b>%{{y}}</b><br>{name}: %{{x:.1f}} %<br>{absolute_label}: %{{customdata}}<extra></extra>",
    )


def customer_segments_table(segments: pd.DataFrame) -> pd.DataFrame:
    """The figures behind the chart, formatted like the chart and the KPIs."""
    return pd.DataFrame({
        "Customers": segments["customers"].map(format_count),
        "Share of customers": segments["customer_share"].map(format_percent),
        "Revenue": segments["revenue"].map(format_amount),
        "Share of revenue": segments["revenue_share"].map(format_percent),
        "Revenue per customer": segments["revenue_per_customer"].map(format_amount),
    }, index=pd.Index(segments.index, name="Segment"))


# --- Geography axis (T28) ----------------------------------------------------------------------------

TOP_STATES = 3


def revenue_by_state(pedidos: pd.DataFrame) -> pd.DataFrame:
    """One row per customer state, highest revenue first: revenue, share, orders, average ticket and name.

    Revenue is the sum of payment_total over orders of every status, the rule of the "Total revenue" KPI.
    """
    states = (
        pedidos.groupby("customer_state")
        .agg(revenue=("payment_total", "sum"), orders=("payment_total", "size"))
        .sort_values("revenue", ascending=False, kind="stable")  # ties keep the alphabetical order
    )
    states["share"] = states["revenue"] / states["revenue"].sum()
    states["average_ticket"] = states["revenue"] / states["orders"]
    states["name"] = [STATE_NAMES.get(code, code) for code in states.index]
    return states


def state_revenue_headline(states: pd.DataFrame) -> tuple[str, str | None]:
    """Title and subtitle stating how concentrated the revenue of the selection is."""
    top_name, top_share = states["name"].iloc[0], states["share"].iloc[0]
    if len(states) == 1:
        return f"All revenue in this selection comes from {top_name}", None
    if len(states) <= TOP_STATES:
        return f"{top_name} brings {format_percent(top_share)} of the selected states' revenue", None
    top_states_share = states["share"].head(TOP_STATES).sum()
    return (f"{TOP_STATES} states bring {format_percent(top_states_share)} of revenue",
            f"{top_name} alone: {format_percent(top_share)}")


def state_revenue_figure(states: pd.DataFrame, theme: str = "light") -> go.Figure:
    colors = colors_for(EMPHASIS_COLORS, theme)
    title, subtitle = state_revenue_headline(states)
    is_top = [rank < TOP_STATES for rank in range(len(states))]
    figure = go.Figure(go.Bar(
        y=list(states.index), x=states["revenue"], orientation="h",
        marker_color=[colors["accent"] if top else colors["context"] for top in is_top],
        text=[format_percent(share) if top else "" for share, top in zip(states["share"], is_top)],
        textposition="outside", cliponaxis=False,
        customdata=list(zip(states["name"], states["revenue"].map(format_amount), states["share"].map(format_percent),
                            states["orders"].map(format_count), states["average_ticket"].map(format_amount))),
        hovertemplate=("<b>%{customdata[0]} (%{y})</b><br>Revenue: %{customdata[1]}<br>Share: %{customdata[2]}"
                       "<br>Orders: %{customdata[3]}<br>Average ticket: %{customdata[4]}<extra></extra>"),
    ))
    figure.update_layout(
        title={"text": title, "subtitle": {"text": subtitle or ""}},
        height=max(320, 140 + 24 * len(states)), bargap=0.25, barcornerradius=4, showlegend=False,
        margin={"t": 90},
    )
    figure.update_xaxes(title_text="Revenue (R$)", tickprefix="R$ ", tickformat="~s",
                        range=[0, states["revenue"].max() * 1.15])
    figure.update_yaxes(type="category", categoryorder="array", categoryarray=list(reversed(states.index)))
    return figure


def state_revenue_table(states: pd.DataFrame) -> pd.DataFrame:
    """The figures behind the chart, in the order of the bars, formatted like the tooltip."""
    return pd.DataFrame({
        "State": states["name"],
        "Revenue": states["revenue"].map(format_amount),
        "Share": states["share"].map(format_percent),
        "Orders": states["orders"].map(format_count),
        "Average ticket": states["average_ticket"].map(format_amount),
    }, index=pd.Index(states.index, name="Code"))
