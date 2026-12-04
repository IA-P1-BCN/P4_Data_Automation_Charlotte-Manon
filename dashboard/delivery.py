"""Delivery and satisfaction tab (T39): do late deliveries hurt the review score?

Pure functions with no Streamlit, so they can be tested on their own. They work on the delivered orders
of `pedidos` (`is_late` and `delivery_days` are only filled for those, README 5.5).
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from charts import EMPHASIS_COLORS, STATE_NAMES, TOP_N, colors_for, highlight_colors
from kpis import format_count, format_percent

ON_TIME, LATE = "On time", "Late"
BAND_LABELS = ("Up to 7 days", "8–14 days", "15–21 days", "22 days or more")
BAND_EDGES = (7, 14, 21)  # last day of the first three bands
MIN_STATE_ORDERS = 100  # delivered orders a state needs for its late rate to be shown (confirmed, T39 #130)
MIN_COMPARISON_ORDERS = 30  # delivered orders with a review needed to compare on time and late
SAME_SCORE_GAP = 0.05  # below this gap in points, on time and late score the same


def delivered_orders(pedidos: pd.DataFrame) -> pd.DataFrame:
    """The orders that were delivered, the only ones with a delivery time and a lateness."""
    delivered = pedidos[pedidos["is_late"].notna() & pedidos["delivery_days"].notna()]
    # The CSV is read as Int64, so only a corrupt file can hold another value; the ValueError below is a safety net.
    unexpected = delivered.loc[~delivered["is_late"].isin([0, 1]), "is_late"].unique()
    if len(unexpected):  # score_by_lateness would turn them into NaN and groupby would drop those orders silently
        raise ValueError(f"is_late must be 0 or 1, found {sorted(unexpected.tolist())}")
    return delivered


# --- View 1: review score on time vs late, and by delivery-time band ----------------------------------


def scored_orders(delivered: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """The delivered orders with a review, and how many were left out for having none."""
    scored = delivered[delivered["review_score"].notna()]
    return scored, len(delivered) - len(scored)


def can_compare(scored: pd.DataFrame) -> bool:
    """Enough reviewed orders, with some on time and some late, for the comparison to mean something."""
    if len(scored) < MIN_COMPARISON_ORDERS:
        return False
    return scored["is_late"].nunique() == 2


def score_by_lateness(scored: pd.DataFrame) -> pd.DataFrame:
    """Average review score and number of orders for on time and late, in this order."""
    label = scored["is_late"].map({0: ON_TIME, 1: LATE})
    return summarise_scores(scored, label, [ON_TIME, LATE])


def score_by_band(scored: pd.DataFrame) -> pd.DataFrame:
    """Average review score and number of orders per delivery-time band; an empty band has no average."""
    edges = [-float("inf"), *BAND_EDGES, float("inf")]
    band = pd.cut(scored["delivery_days"].astype(float), bins=edges, labels=BAND_LABELS)
    return summarise_scores(scored, band, list(BAND_LABELS))


def summarise_scores(scored: pd.DataFrame, groups: pd.Series, order: list[str]) -> pd.DataFrame:
    summary = scored.groupby(groups, observed=False)["review_score"].agg(["mean", "size"])
    summary.columns = ["score", "orders"]
    return summary.reindex(order)


def review_gap_headline(by_lateness: pd.DataFrame) -> str:
    """Title stating the gap between late and on-time orders, whichever way it goes."""
    on_time, late = by_lateness.loc[ON_TIME, "score"], by_lateness.loc[LATE, "score"]
    gap = late - on_time
    if abs(gap) < SAME_SCORE_GAP:
        return f"Late and on-time orders get the same review score: {late:.1f} vs {on_time:.1f}"
    direction = "lower" if gap < 0 else "higher"
    return f"Late orders score {abs(gap):.1f} points {direction}: {late:.1f} vs {on_time:.1f}"


def small_group_caption(by_lateness: pd.DataFrame) -> str | None:
    """Warning when the on-time or late bar rests on fewer than MIN_COMPARISON_ORDERS reviewed orders."""
    small = [f"{group.lower()} ({format_count(by_lateness.loc[group, 'orders'])})"
             for group in (ON_TIME, LATE) if by_lateness.loc[group, "orders"] < MIN_COMPARISON_ORDERS]
    if not small:
        return None
    return (f"Small sample: the {' and '.join(small)} bar rests on fewer than {MIN_COMPARISON_ORDERS} "
            "reviewed orders, read the gap as indicative.")


def missing_review_caption(left_out: int) -> str | None:
    if left_out == 0:
        return None
    noun = "order" if left_out == 1 else "orders"
    return f"{format_count(left_out)} delivered {noun} without a review left out of the averages."


def review_figure(by_lateness: pd.DataFrame, by_band: pd.DataFrame, theme: str = "light") -> go.Figure:
    colors = colors_for(EMPHASIS_COLORS, theme)
    figure = make_subplots(rows=1, cols=2, shared_yaxes=True, column_widths=[0.3, 0.7], horizontal_spacing=0.04)
    worst_band = by_band["score"].idxmin() if by_band["score"].notna().any() else None
    figure.add_trace(score_bars(by_lateness, [colors["context"], colors["accent"]]), row=1, col=1)
    figure.add_trace(
        score_bars(by_band, [colors["accent"] if band == worst_band else colors["context"] for band in by_band.index]),
        row=1, col=2,
    )
    figure.update_layout(
        title={"text": review_gap_headline(by_lateness),
               "subtitle": {"text": "Left: by lateness. Right: by days between purchase and delivery"}},
        height=420, showlegend=False, bargap=0.3, barcornerradius=4, margin={"t": 90},
    )
    figure.update_yaxes(title_text="Average review score (1 to 5)", range=[0, 5.5], dtick=1, row=1, col=1)
    figure.update_xaxes(title_text="Delivery", row=1, col=1)
    figure.update_xaxes(title_text="Delivery time", row=1, col=2)
    return figure


def score_bars(summary: pd.DataFrame, bar_colors: list[str]) -> go.Bar:
    return go.Bar(
        x=list(summary.index), y=summary["score"], marker_color=bar_colors,
        text=summary["score"].map(lambda score: "" if pd.isna(score) else f"{score:.1f}"),
        textposition="outside", cliponaxis=False,
        customdata=summary["orders"].map(format_count),
        hovertemplate="<b>%{x}</b><br>Average score: %{y:.2f}<br>Orders: %{customdata}<extra></extra>",
    )


def review_table(by_lateness: pd.DataFrame, by_band: pd.DataFrame) -> pd.DataFrame:
    """The figures behind the review chart: one row per bar."""
    rows = pd.concat([by_lateness, by_band], keys=["Lateness", "Delivery time"], names=["Group", "Bar"])
    return pd.DataFrame({
        "Average score": rows["score"].map(lambda score: "–" if pd.isna(score) else f"{score:.2f}"),
        "Orders": rows["orders"].map(format_count),
    })


# --- Views 2 and 3: late rate and number of late orders in the worst states ---------------------------


def late_rate_ranking(delivered: pd.DataFrame, min_orders: int = MIN_STATE_ORDERS,
                      n: int = TOP_N) -> tuple[pd.DataFrame, int]:
    """The n states with the highest late rate, among those with at least `min_orders` delivered orders.

    Returns the ranking (delivered orders, late orders, late rate, name; highest rate first, ties by code)
    and the number of states left out for having fewer delivered orders.
    """
    states = delivered.groupby("customer_state").agg(
        delivered=("is_late", "size"), late_orders=("is_late", lambda late: int((late == 1).sum())))
    left_out = int((states["delivered"] < min_orders).sum())
    states = states[states["delivered"] >= min_orders].copy()
    states["late_rate"] = states["late_orders"] / states["delivered"]
    states["name"] = [STATE_NAMES.get(code, code) for code in states.index]
    ranking = states.sort_values("late_rate", ascending=False, kind="stable").head(n)
    return ranking, left_out


def overall_late_rate(delivered: pd.DataFrame) -> float:
    return float((delivered["is_late"] == 1).mean())


def left_out_caption(left_out: int, min_orders: int = MIN_STATE_ORDERS) -> str | None:
    if left_out == 0:
        return None
    noun = "state" if left_out == 1 else "states"
    return f"{left_out} {noun} left out: fewer than {min_orders} delivered orders, too few for a reliable rate."


def late_rate_headline(ranking: pd.DataFrame, overall: float) -> tuple[str, str]:
    top = ranking.iloc[0]
    return (f"{top['name']} has the highest late rate: {format_percent(top['late_rate'])} of its deliveries",
            f"All delivered orders of the selection: {format_percent(overall)} late")


def late_orders_headline(ranking: pd.DataFrame, delivered: pd.DataFrame) -> tuple[str, str]:
    total_late = int((delivered["is_late"] == 1).sum())
    shown = int(ranking["late_orders"].sum())
    share = shown / total_late if total_late else 0.0
    return (f"These {len(ranking)} states hold {format_percent(share)} of the late orders",
            f"{format_count(shown)} of {format_count(total_late)} late orders, same states and order as above")


def ranking_bars(ranking: pd.DataFrame, values: pd.Series, text: pd.Series, hover: str,
                 theme: str) -> go.Bar:
    colors = colors_for(EMPHASIS_COLORS, theme)
    return go.Bar(
        y=list(ranking.index), x=values, orientation="h", text=text, textposition="outside", cliponaxis=False,
        marker_color=highlight_colors(colors, len(ranking)),
        customdata=list(zip(ranking["name"], ranking["delivered"].map(format_count),
                            ranking["late_orders"].map(format_count), ranking["late_rate"].map(format_percent))),
        hovertemplate=hover,
    )


def ranking_layout(figure: go.Figure, ranking: pd.DataFrame, title: str, subtitle: str, axis_title: str,
                   top: float) -> go.Figure:
    figure.update_layout(
        title={"text": title, "subtitle": {"text": subtitle}},
        height=max(320, 140 + 28 * len(ranking)), bargap=0.25, barcornerradius=4, showlegend=False,
        margin={"t": 90},
    )
    figure.update_xaxes(title_text=axis_title, range=[0, top * 1.2])
    figure.update_yaxes(title_text="Customer state", type="category", categoryorder="array",
                        categoryarray=list(ranking.index)[::-1])
    return figure


def late_rate_figure(ranking: pd.DataFrame, overall: float, theme: str = "light") -> go.Figure:
    title, subtitle = late_rate_headline(ranking, overall)
    hover = ("<b>%{customdata[0]} (%{y})</b><br>Late rate: %{customdata[3]}<br>Late orders: %{customdata[2]}"
             "<br>Delivered orders: %{customdata[1]}<extra></extra>")
    figure = go.Figure(ranking_bars(ranking, ranking["late_rate"], ranking["late_rate"].map(format_percent),
                                    hover, theme))
    figure.add_vline(x=overall, line_dash="dot", annotation_text="All states", annotation_position="top")
    figure.update_xaxes(tickformat=".0%")
    return ranking_layout(figure, ranking, title, subtitle, "Late deliveries (% of delivered orders)",
                          max(ranking["late_rate"].max(), overall))


def late_orders_figure(ranking: pd.DataFrame, delivered: pd.DataFrame, theme: str = "light") -> go.Figure:
    title, subtitle = late_orders_headline(ranking, delivered)
    hover = ("<b>%{customdata[0]} (%{y})</b><br>Late orders: %{customdata[2]}<br>Late rate: %{customdata[3]}"
             "<br>Delivered orders: %{customdata[1]}<extra></extra>")
    figure = go.Figure(ranking_bars(ranking, ranking["late_orders"], ranking["late_orders"].map(format_count),
                                    hover, theme))
    return ranking_layout(figure, ranking, title, subtitle, "Late orders", ranking["late_orders"].max())


def late_ranking_table(ranking: pd.DataFrame) -> pd.DataFrame:
    """The figures behind views 2 and 3, in the order of the bars, formatted like the tooltip."""
    return pd.DataFrame({
        "State": ranking["name"],
        "Late rate": ranking["late_rate"].map(format_percent),
        "Late orders": ranking["late_orders"].map(format_count),
        "Delivered orders": ranking["delivered"].map(format_count),
    }, index=pd.Index(ranking.index, name="Code"))
