"""Chart data and figures for the dashboard's analysis axes.

Pure functions with no Streamlit, so they can be tested on their own.
"""

from collections.abc import Collection

import pandas as pd
import plotly.graph_objects as go

from kpis import SPARSE_EDGE_SHARE, format_brl, format_count, format_percent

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


TOP_HIGHLIGHTED = 3  # bars in the accent colour, the rest in the context grey
# Also the number of states named in the "N states bring X % of revenue" title: the two follow each other on purpose.


def colors_for(palette: dict[str, dict[str, str]], theme: str) -> dict[str, str]:
    return palette.get(theme, palette["light"])


def highlight_colors(colors: dict[str, str], count: int) -> list[str]:
    """One colour per bar, best first: the accent for the first TOP_HIGHLIGHTED bars, the context grey for the rest."""
    return [colors["accent"] if rank < TOP_HIGHLIGHTED else colors["context"] for rank in range(count)]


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


def revenue_by_state(pedidos: pd.DataFrame) -> pd.DataFrame:
    """One row per customer state, highest revenue first: revenue, share, orders, average ticket and name.

    Revenue is the sum of payment_total over orders of every status, the rule of the "Total revenue" KPI.
    """
    states = (
        pedidos.groupby("customer_state")
        # size counts every order, empty payment_total included: never switch it to count. mean skips the empty ones.
        .agg(revenue=("payment_total", "sum"), orders=("payment_total", "size"),
             average_ticket=("payment_total", "mean"))
        .sort_values("revenue", ascending=False, kind="stable")  # ties keep the alphabetical order
    )
    states["share"] = states["revenue"] / states["revenue"].sum()
    states["name"] = [STATE_NAMES.get(code, code) for code in states.index]
    return states


def state_revenue_headline(states: pd.DataFrame) -> tuple[str, str | None]:
    """Title and subtitle stating how concentrated the revenue of the selection is."""
    top_name, top_share = states["name"].iloc[0], states["share"].iloc[0]
    if len(states) == 1:
        return f"All revenue in this selection comes from {top_name}", None
    if len(states) <= TOP_HIGHLIGHTED:
        return f"{top_name} brings {format_percent(top_share)} of the selected states' revenue", None
    top_states_share = states["share"].head(TOP_HIGHLIGHTED).sum()
    return (f"{TOP_HIGHLIGHTED} states bring {format_percent(top_states_share)} of revenue",
            f"{top_name} alone: {format_percent(top_share)}")


def state_revenue_figure(states: pd.DataFrame, theme: str = "light") -> go.Figure:
    colors = colors_for(EMPHASIS_COLORS, theme)
    title, subtitle = state_revenue_headline(states)
    is_top = [rank < TOP_HIGHLIGHTED for rank in range(len(states))]
    figure = go.Figure(go.Bar(
        y=list(states.index), x=states["revenue"], orientation="h",
        marker_color=highlight_colors(colors, len(is_top)),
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


# Map of revenue by state (T33): the sequential scale runs from a pale tint to the accent of each theme.
MAP_SCALES = {
    "light": ["#dbeafc", "#257de0"],
    "dark": ["#24456b", "#338ced"],
}


MAP_SUBTITLE = ("Darker means more revenue; grey states have no order in the selected years. "
                "Click a state to filter on it")
UNSELECTED_OPACITY = 0.5  # states with data that are not in the sidebar selection


def toggle_state(selection: list[str], clicked: str, available: Collection[str]) -> list[str]:
    """The selection after a click on `clicked`: added if absent, removed if present, ignored without data."""
    if clicked not in available:
        return list(selection)
    if clicked in selection:
        return [code for code in selection if code != clicked]
    return sorted([*selection, clicked])


def state_map_figure(states: pd.DataFrame, geojson: dict, selected: Collection[str] = (),
                     theme: str = "light") -> go.Figure:
    """Choropleth of the revenue by state; states without any order stay in the context grey.

    `selected` are the states of the sidebar filter: when there are some, the other states are faded.
    """
    colors = colors_for(EMPHASIS_COLORS, theme)
    all_codes = [feature["id"] for feature in geojson["features"]]
    top_name, top_share = states["name"].iloc[0], states["share"].iloc[0]
    headline = f"{top_name} is the biggest market, with {format_percent(top_share)} of revenue"
    figure = go.Figure([
        go.Choropleth(
            geojson=geojson, locations=all_codes, z=[0] * len(all_codes), hoverinfo="skip", showscale=False,
            colorscale=[[0, colors["context"]], [1, colors["context"]]], marker_line_color="white",
            marker_line_width=0.5,
        ),
        go.Choropleth(
            geojson=geojson, locations=list(states.index), z=states["revenue"],
            colorscale=MAP_SCALES.get(theme, MAP_SCALES["light"]),
            marker_line_color="white", marker_line_width=0.5,
            colorbar={"title": {"text": "Revenue (R$)"}, "tickprefix": "R$ ", "tickformat": "~s"},
            selectedpoints=[i for i, code in enumerate(states.index) if code in selected] if selected else None,
            unselected={"marker": {"opacity": UNSELECTED_OPACITY}},
            customdata=list(zip(states["name"], states["revenue"].map(format_amount),
                                states["share"].map(format_percent), states["orders"].map(format_count))),
            hovertemplate=("<b>%{customdata[0]} (%{location})</b><br>Revenue: %{customdata[1]}"
                           "<br>Share: %{customdata[2]}<br>Orders: %{customdata[3]}<extra></extra>"),
        ),
    ])
    figure.update_layout(
        title={"text": headline, "subtitle": {"text": MAP_SUBTITLE}},
        showlegend=False, height=520, margin={"t": 90, "b": 10},
    )
    figure.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
    return figure


# --- Time axis (T29) ---------------------------------------------------------------------------------

STABLE_TICKET_CHANGE = 0.05  # within this change, growth is attributed to the number of orders
MAX_MONTHS_WITH_MARKERS = 12  # up to this many months each month gets a point and a tick; beyond, a plain line
SURFACE_COLORS = {"light": "#ffffff", "dark": "#0e1117"}  # Streamlit's page background, for the marker ring


def monthly_trend(pedidos: pd.DataFrame) -> pd.DataFrame:
    """One row per calendar month (pd.Period) from the first to the last month: orders, revenue, average ticket.

    A month with no order inside the period has 0 orders, 0 revenue and no average ticket; a month with only
    unpaid orders (empty payment_total) has orders but no average ticket.
    """
    month = pd.PeriodIndex.from_fields(
        year=pedidos["purchase_year"].to_numpy(dtype=int), month=pedidos["purchase_month"].to_numpy(dtype=int),
        freq="M",
    )
    # size counts every order, empty payment_total included: never switch it to count. count is the paid orders.
    monthly = pedidos.groupby(month).agg(
        orders=("payment_total", "size"), paid_orders=("payment_total", "count"), revenue=("payment_total", "sum"))
    monthly = monthly.reindex(pd.period_range(monthly.index.min(), monthly.index.max(), freq="M"), fill_value=0)
    monthly.index.name = "month"
    monthly["average_ticket"] = monthly["revenue"] / monthly["paid_orders"].where(monthly["paid_orders"] > 0)
    return monthly


def trim_sparse_edges(monthly: pd.DataFrame) -> tuple[pd.DataFrame, list[tuple[pd.Period, pd.Period]]]:
    """Drop leading and trailing months with too few orders; return the shown months and the hidden ranges."""
    dense = (monthly["orders"] >= SPARSE_EDGE_SHARE * monthly["orders"].max()).to_numpy()
    first, last = dense.argmax(), len(dense) - 1 - dense[::-1].argmax()
    hidden = []
    if first > 0:
        hidden.append((monthly.index[0], monthly.index[first - 1]))
    if last < len(monthly) - 1:
        hidden.append((monthly.index[last + 1], monthly.index[-1]))
    return monthly.iloc[first:last + 1], hidden


def hidden_months_caption(hidden: list[tuple[pd.Period, pd.Period]]) -> str | None:
    if not hidden:
        return None
    ranges = ", ".join(format_month_range(start, end) for start, end in hidden)
    return (f"Hidden at the edges, with fewer than {SPARSE_EDGE_SHARE * 100:.0f} % of the busiest month's orders: "
            f"{ranges}.")


def growth_headline(monthly: pd.DataFrame) -> tuple[str, str | None]:
    """Year-over-year growth of the latest year's months against the same months a year before."""
    latest_year = monthly.index.max().year
    latest = monthly[monthly.index.year == latest_year]
    previous_months = latest.index - 12
    if not previous_months.isin(monthly.index).all():
        return busiest_month_title(monthly), None
    previous = monthly.loc[previous_months]
    # Nothing to compare when the earlier months have no order or no revenue, or when either period has no paid
    # order: the ratios below would divide by zero.
    if (previous["orders"].sum() == 0 or previous["revenue"].sum() == 0
            or previous["paid_orders"].sum() == 0 or latest["paid_orders"].sum() == 0):
        return busiest_month_title(monthly), None
    revenue_change = latest["revenue"].sum() / previous["revenue"].sum() - 1
    orders_change = latest["orders"].sum() / previous["orders"].sum() - 1
    ticket_change = ((latest["revenue"].sum() / latest["paid_orders"].sum())
                     / (previous["revenue"].sum() / previous["paid_orders"].sum()) - 1)
    direction = "up" if revenue_change >= 0 else "down"
    title = f"Revenue {direction} {abs(revenue_change) * 100:.0f} % on the same months of {latest_year - 1}"
    return title, growth_driver(orders_change, ticket_change)


def growth_driver(orders_change: float, ticket_change: float) -> str:
    orders, ticket = format_change(orders_change), format_change(ticket_change)
    if abs(ticket_change) > STABLE_TICKET_CHANGE:
        return f"Orders {orders}, average ticket {ticket}"
    if orders_change >= 0:
        return f"Driven by more orders ({orders}), not bigger baskets ({ticket})"
    return f"Driven by fewer orders ({orders}), not smaller baskets ({ticket})"


def busiest_month_title(monthly: pd.DataFrame) -> str:
    peak = monthly["revenue"].idxmax()
    return f"Busiest month: {peak.strftime('%B %Y')}, {format_compact_amount(monthly.loc[peak, 'revenue'])}"


def monthly_trend_figure(monthly: pd.DataFrame, theme: str = "light") -> go.Figure:
    accent = colors_for(EMPHASIS_COLORS, theme)["accent"]
    surface = SURFACE_COLORS.get(theme, SURFACE_COLORS["light"])
    title, subtitle = growth_headline(monthly)
    months = monthly.index.to_timestamp()
    few_months = len(monthly) <= MAX_MONTHS_WITH_MARKERS
    peak = monthly["revenue"].idxmax()
    peak_revenue = monthly.loc[peak, "revenue"]
    figure = go.Figure([
        go.Scatter(
            x=months, y=monthly["revenue"], mode="lines+markers" if few_months else "lines",
            line={"color": accent, "width": 2}, marker={"color": accent, "size": 7},
            customdata=list(zip(monthly["revenue"].map(format_amount), monthly["orders"].map(format_count),
                                monthly["average_ticket"].map(format_amount))),
            hovertemplate=("Revenue: %{customdata[0]}<br>Orders: %{customdata[1]}"
                           "<br>Average ticket: %{customdata[2]}<extra></extra>"),
        ),
        go.Scatter(
            x=[peak.to_timestamp()], y=[peak_revenue], mode="markers+text", hoverinfo="skip",
            marker={"color": accent, "size": 10, "line": {"color": surface, "width": 2}},
            text=[f"{format_month(peak)}: {format_compact_amount(peak_revenue)}"], textposition="top center",
        ),
    ])
    figure.update_layout(
        title={"text": title, "subtitle": {"text": subtitle or ""}},
        showlegend=False, hovermode="x unified", margin={"t": 90},
    )
    # One tick per month while there are few: left to itself Plotly picks day ticks, all reading "Oct 2016".
    figure.update_xaxes(title_text="Purchase month", tickformat="%b %Y", hoverformat="%B %Y",
                        dtick="M1" if few_months else None)
    figure.update_yaxes(title_text="Revenue (R$)", tickprefix="R$ ", tickformat="~s", range=[0, peak_revenue * 1.2])
    return figure


def monthly_trend_table(monthly: pd.DataFrame) -> pd.DataFrame:
    """The figures behind the chart, one row per shown month, formatted like the tooltip."""
    return pd.DataFrame({
        "Orders": monthly["orders"].map(format_count),
        "Revenue": monthly["revenue"].map(format_amount),
        "Average ticket": monthly["average_ticket"].map(format_amount),
    }).set_axis(pd.Index([format_month(month) for month in monthly.index], name="Month"))


def format_month(month: pd.Period) -> str:
    return month.strftime("%b %Y")


def format_month_range(start: pd.Period, end: pd.Period) -> str:
    if start == end:
        return format_month(start)
    if start.year == end.year:
        return f"{start.strftime('%b')}–{format_month(end)}"
    return f"{format_month(start)} – {format_month(end)}"


def format_change(change: float) -> str:
    return f"{round(change * 100):+d} %"


def format_compact_amount(amount: float) -> str:
    if amount >= 1_000_000:
        return f"R$ {amount / 1_000_000:.2f}M"
    if amount >= 1_000:
        return f"R$ {amount / 1_000:.0f}k"
    return f"R$ {amount:.0f}"


# --- Sellers and categories axis (T30) ---------------------------------------------------------------

TOP_N = 10
UNKNOWN_CATEGORY = "unknown"
SELLER_ID_LENGTH = 8


def top_sellers(catalogo: pd.DataFrame, n: int = TOP_N) -> pd.DataFrame:
    """The n sellers with the most revenue (sum of item price), by seller_id, with their share of all revenue."""
    return top_by(catalogo, "seller_id", n)


def top_categories(catalogo: pd.DataFrame, n: int = TOP_N) -> pd.DataFrame:
    """The n categories with the most revenue; items without a category count as "unknown"."""
    return top_by(catalogo.assign(category_en=catalogo["category_en"].fillna(UNKNOWN_CATEGORY)), "category_en", n)


def top_by(catalogo: pd.DataFrame, column: str, n: int) -> pd.DataFrame:
    """Revenue, items and share of the selection's total revenue, highest revenue first (ties keep key order)."""
    groups = (
        catalogo.groupby(column)
        .agg(revenue=("price", "sum"), items=("price", "size"))
        .sort_values("revenue", ascending=False, kind="stable")
    )
    total = groups["revenue"].sum()
    groups["share"] = groups["revenue"] / total if total > 0 else 0.0  # items priced 0: no NaN in the headline
    return groups.head(n)


def short_seller_id(seller_id: str) -> str:
    return seller_id[:SELLER_ID_LENGTH]


def category_label(category: str) -> str:
    return category.replace("_", " ")


def ranking_headline(ranking: pd.DataFrame, singular: str, plural: str) -> tuple[str, str | None]:
    """Title and subtitle: how much of the revenue the top of the ranking brings."""
    if len(ranking) == 1:
        return f"The only {singular} in this selection brings all the revenue", None
    shown = len(ranking)
    return (f"The top {shown} {plural} bring {format_percent(ranking['share'].sum())} of revenue",
            f"The best one alone: {format_percent(ranking['share'].iloc[0])}")


def ranking_figure(ranking: pd.DataFrame, labels: list[str], title: str, subtitle: str | None, axis_title: str,
                   hover_names: list[str], theme: str = "light") -> go.Figure:
    colors = colors_for(EMPHASIS_COLORS, theme)
    figure = go.Figure(go.Bar(
        y=labels, x=ranking["revenue"], orientation="h",
        marker_color=highlight_colors(colors, len(ranking)),
        text=ranking["share"].map(format_percent), textposition="outside", cliponaxis=False,
        customdata=list(zip(hover_names, ranking["revenue"].map(format_amount), ranking["share"].map(format_percent),
                            ranking["items"].map(format_count))),
        hovertemplate=("<b>%{customdata[0]}</b><br>Revenue: %{customdata[1]}<br>Share: %{customdata[2]}"
                       "<br>Items sold: %{customdata[3]}<extra></extra>"),
    ))
    figure.update_layout(
        title={"text": title, "subtitle": {"text": subtitle or ""}},
        height=max(320, 140 + 28 * len(ranking)), bargap=0.25, barcornerradius=4, showlegend=False,
        margin={"t": 90},
    )
    figure.update_xaxes(title_text="Revenue (R$)", tickprefix="R$ ", tickformat="~s",
                        range=[0, ranking["revenue"].max() * 1.2])
    figure.update_yaxes(title_text=axis_title, type="category", categoryorder="array", categoryarray=labels[::-1])
    return figure


def top_sellers_figure(sellers: pd.DataFrame, theme: str = "light") -> go.Figure:
    title, subtitle = ranking_headline(sellers, "seller", "sellers")
    return ranking_figure(sellers, [short_seller_id(seller) for seller in sellers.index], title, subtitle,
                          "Seller", list(sellers.index), theme)


def top_categories_figure(categories: pd.DataFrame, theme: str = "light") -> go.Figure:
    title, subtitle = ranking_headline(categories, "category", "categories")
    labels = [category_label(category) for category in categories.index]
    return ranking_figure(categories, labels, title, subtitle, "Category", labels, theme)


def ranking_table(ranking: pd.DataFrame, index_name: str) -> pd.DataFrame:
    """The figures behind a ranking chart, in the order of the bars, formatted like the tooltip."""
    return pd.DataFrame({
        "Revenue": ranking["revenue"].map(format_amount),
        "Share": ranking["share"].map(format_percent),
        "Items sold": ranking["items"].map(format_count),
    }, index=pd.Index(ranking.index, name=index_name))
