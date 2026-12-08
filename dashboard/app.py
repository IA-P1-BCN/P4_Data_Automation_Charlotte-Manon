"""Olist dashboard: reads the 3 contract CSVs from output/ (README section 5)."""

import json
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import pandas as pd
import streamlit as st
from freshness import DataVersions, current_versions, data_as_of, has_new_data

from charts import (
    customer_segments,
    customer_segments_figure,
    customer_segments_table,
    hidden_months_caption,
    monthly_trend,
    monthly_trend_figure,
    monthly_trend_table,
    ranking_table,
    revenue_by_state,
    state_map_figure,
    state_revenue_figure,
    state_revenue_table,
    toggle_state,
    top_categories,
    top_categories_figure,
    top_sellers,
    top_sellers_figure,
    trim_sparse_edges,
)
from delivery import (
    MIN_STATE_ORDERS,
    can_compare,
    delivered_orders,
    late_orders_figure,
    late_ranking_table,
    late_rate_figure,
    late_rate_ranking,
    left_out_caption,
    missing_review_caption,
    overall_late_rate,
    review_figure,
    review_table,
    score_by_band,
    score_by_lateness,
    scored_orders,
    small_group_caption,
)
from kpis import (
    Kpi,
    YearComparison,
    comparison_note,
    customer_and_service_kpis,
    headline,
    headline_fallback,
    required_kpis,
    seller_kpis,
    small_sample_note,
    year_comparison,
)
from tables import state_summary, to_csv_bytes

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
GEOJSON_PATH = Path(__file__).resolve().parent / "assets" / "brazil_states.geojson"
FILM_PATH = Path(__file__).resolve().parent / "assets" / "where-the-parcels-go.mp4"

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
FILTERABLE_DATASETS = ("pedidos", "catalogo_productos")

ETL_COMMAND = "docker compose run --rm etl"
MOCK_COMMAND = (
    "docker compose run --rm --no-deps -v ./dashboard:/app/dashboard etl "
    "python dashboard/mock_data.py"
)

SHOWN_VERSIONS_KEY = "shown_data_versions"  # session state: modification times of the CSVs the last run loaded
NEW_DATA_CHECK_EVERY = "30s"
# The widget keys are also the URL parameter names (`?year=2017&state=SP`), see `bind="query-params"` below.
YEAR_FILTER_KEY = "year"
STATE_FILTER_KEY = "state"
MAP_KEY = "state_map"
MOCK_ID_COLUMNS = {"pedidos": "order_id", "vendedores": "seller_id", "catalogo_productos": "order_id"}


def main() -> None:
    st.set_page_config(page_title="Olist dashboard", page_icon="📦", layout="wide")
    st.title("Olist marketplace dashboard")
    datasets = load_datasets()
    render_data_freshness()
    if is_mock_data(datasets):
        show_mock_banner()
    filters = render_sidebar_filters(datasets["pedidos"])
    st.caption(describe_filters(filters))
    filtered = apply_filters_to_datasets(datasets, filters)
    show_unplaced_orders_caption(datasets["pedidos"], filters)
    if filtered["pedidos"].empty:
        st.caption("0 orders shown")
        st.info("No order matches the selected years and states.")
        st.stop()
    comparison = previous_year_comparison(datasets["pedidos"], filters)
    render_headline(filtered["pedidos"], comparison)
    st.caption(f"{len(filtered['pedidos']):,} orders shown")
    sample_note = small_sample_note(len(filtered["pedidos"]))
    if sample_note:
        st.warning(sample_note, icon="⚠️")
    render_kpis(filtered["pedidos"], comparison)
    overview_tab, delivery_tab, film_tab = st.tabs(["Overview", "Delivery and satisfaction", "Film"])
    with overview_tab:
        render_customer_section(filtered["pedidos"])
        render_state_revenue_section(filtered["pedidos"], datasets["pedidos"], filters)
        render_monthly_trend_section(filtered["pedidos"])
        render_sellers_and_categories_section(filtered["catalogo_productos"])
        render_summary_table_section(filtered["pedidos"])
    with delivery_tab:
        render_delivery_tab(filtered["pedidos"])
    with film_tab:
        render_film_tab(FILM_PATH)


def load_datasets() -> dict[str, pd.DataFrame]:
    """Load the 3 CSVs, or explain how to create them and stop the page."""
    missing = missing_csv_names()
    if missing:
        show_missing_data(missing)
        st.stop()
    datasets = {}
    versions = csv_versions()
    st.session_state[SHOWN_VERSIONS_KEY] = versions
    for name in CSV_DTYPES:
        try:
            datasets[name] = load_csv(name, versions[name])
        except (ValueError, KeyError) as error:  # a corrupt, partial or wrong-schema file
            show_unreadable_csv(name, error)
            st.stop()
    return datasets


def csv_path(name: str) -> Path:
    return OUTPUT_DIR / f"{name}.csv"


def csv_versions() -> DataVersions:
    """Modification time of each contract CSV on disk now."""
    return current_versions({name: csv_path(name) for name in CSV_DTYPES})


def render_data_freshness() -> None:
    """'Data as of' date with a Refresh button, and a banner when the files changed since the last load.

    The latest files always win: every run of the page (any click, or Refresh) reloads what is on disk, and the
    mtime in the `load_csv` cache key makes a rewritten file miss the cache. The date shown is the one of the files
    this run loaded; the banner only tells an idle page that newer files exist.
    """
    date_column, button_column = st.columns([0.8, 0.2], vertical_alignment="center")
    date_column.caption(data_as_of(st.session_state[SHOWN_VERSIONS_KEY]))
    button_column.button("Refresh data", key="refresh_header")  # a click reruns the page, which reloads the files
    render_new_data_banner()


@st.fragment(run_every=NEW_DATA_CHECK_EVERY)
def render_new_data_banner() -> None:
    """Checks the files every NEW_DATA_CHECK_EVERY, without rerunning the whole page."""
    if has_new_data(st.session_state[SHOWN_VERSIONS_KEY], csv_versions()):
        st.info("New data is available: the files in `output/` changed since this page was loaded.", icon="🔄")
        if st.button("Refresh now", key="refresh_banner"):
            st.rerun()  # a fragment only reruns itself: the whole page must reload the data


def missing_csv_names() -> list[str]:
    return [name for name in CSV_DTYPES if not csv_path(name).exists()]


@st.cache_data
def load_csv(name: str, modified_time: float) -> pd.DataFrame:
    """Read one contract CSV. `modified_time` is part of the cache key, so a rewritten file is re-read.

    Raises ValueError when the file cannot be parsed, when a value does not fit its column (a decimal in a
    whole-number column makes pandas raise a TypeError, turned into a ValueError here), or when a column of the
    contract is missing.
    """
    try:
        dataset = pd.read_csv(csv_path(name), dtype=CSV_DTYPES[name], parse_dates=DATE_COLUMNS.get(name, False))
    except TypeError as error:
        raise ValueError(f"a value does not fit its column type ({error})") from error
    absent = [column for column in CSV_DTYPES[name] if column not in dataset.columns]
    if absent:
        raise ValueError(f"missing column(s) {', '.join(absent)}")
    return dataset


@st.cache_resource
def load_brazil_geojson() -> dict:
    """State borders of Brazil (feature id = state code), read once."""
    return json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))


def is_mock_data(datasets: dict[str, pd.DataFrame]) -> bool:
    """True when any of the 3 files holds mock rows (a mix of mock and real files is mock data too)."""
    return any(datasets[name][column].str.startswith("mock-").any() for name, column in MOCK_ID_COLUMNS.items())


def show_mock_banner() -> None:
    st.warning("**Mock data.** These figures are invented for development; "
               "they are replaced when the ETL writes the real CSVs.", icon="⚠️")


@dataclass(frozen=True)
class Filters:
    """Selected years and states; an empty list means no restriction."""

    years: list[int]
    states: list[str]


def render_sidebar_filters(pedidos: pd.DataFrame) -> Filters:
    st.sidebar.header("Filters")
    years = st.sidebar.multiselect(
        "Purchase year", sorted(pedidos["purchase_year"].dropna().astype(int).unique()),
        placeholder="All years", key=YEAR_FILTER_KEY, bind="query-params",  # the URL keeps the view
    )
    states = st.sidebar.multiselect(
        "Customer state", sorted(pedidos["customer_state"].dropna().unique()),
        placeholder="All states", key=STATE_FILTER_KEY, bind="query-params",
    )
    st.sidebar.button("Reset filters", on_click=reset_filters, disabled=not (years or states))
    st.sidebar.caption("Filters apply to orders, sold items and the seller KPIs.")
    return Filters(years=years, states=states)


def reset_filters() -> None:
    """Callback of the sidebar button: runs before the rerun, the only moment the widgets can still be changed."""
    st.session_state[YEAR_FILTER_KEY] = []
    st.session_state[STATE_FILTER_KEY] = []


def describe_filters(filters: Filters) -> str:
    """The active filters in one line, for the top of the page (the sidebar can be collapsed)."""
    years = ", ".join(str(year) for year in filters.years) or "all years"
    states = ", ".join(filters.states) or "all states"
    return f"Filters: {years} · {states}"


def apply_filters_to_datasets(datasets: dict[str, pd.DataFrame], filters: Filters) -> dict[str, pd.DataFrame]:
    """Filter the datasets that have year and state; vendedores is kept whole (README 5.4)."""
    return {
        name: apply_filters(dataset, filters) if name in FILTERABLE_DATASETS else dataset
        for name, dataset in datasets.items()
    }


def apply_filters(dataset: pd.DataFrame, filters: Filters) -> pd.DataFrame:
    keep = pd.Series(True, index=dataset.index)
    if filters.years:
        keep &= dataset["purchase_year"].isin(filters.years)
    if filters.states:
        keep &= dataset["customer_state"].isin(filters.states)
    return dataset[keep]


def count_unplaced_orders(pedidos: pd.DataFrame, filters: Filters) -> int:
    """Orders with no year (or no state) that an active year (or state) filter drops without a trace."""
    no_year = pedidos["purchase_year"].isna() if filters.years else pd.Series(False, index=pedidos.index)
    no_state = pedidos["customer_state"].isna() if filters.states else pd.Series(False, index=pedidos.index)
    return int((no_year | no_state).sum())


def show_unplaced_orders_caption(pedidos: pd.DataFrame, filters: Filters) -> None:
    unplaced = count_unplaced_orders(pedidos, filters)
    if unplaced:
        st.caption(f"{unplaced:,} orders with no year or no state are left out by the filters.")


def show_unreadable_csv(name: str, error: Exception) -> None:
    st.error(f"`{name}.csv` in `output/` cannot be read: {error}.")
    st.markdown("The file is corrupt, incomplete or from another version of the pipeline. Generate it again:")
    st.code(ETL_COMMAND, language="bash")


def show_missing_data(missing: list[str]) -> None:
    files = ", ".join(f"`{name}.csv`" for name in missing)
    st.info(f"No data yet: {files} missing from `output/`.")
    st.markdown("Generate the real files with the ETL:")
    st.code(ETL_COMMAND, language="bash")
    st.markdown("Or, to work on the dashboard without MySQL, generate mock files:")
    st.code(MOCK_COMMAND, language="bash")


def previous_year_comparison(pedidos: pd.DataFrame, filters: Filters) -> YearComparison | None:
    """The selected year against the previous one: the state filter applies, the year filter is the comparison."""
    same_states = apply_filters(pedidos, Filters(years=[], states=filters.states))
    return year_comparison(same_states, filters.years)


def render_headline(pedidos: pd.DataFrame, comparison: YearComparison | None) -> None:
    sentence = headline(pedidos, comparison)
    if sentence:
        st.markdown(f"### {sentence}")
    else:
        st.markdown(f"##### {headline_fallback(pedidos)}")


def render_kpis(pedidos: pd.DataFrame, comparison: YearComparison | None) -> None:
    st.subheader("Key figures")
    note = comparison_note(comparison)
    if note:
        st.caption(note)
    render_kpi_row(required_kpis(pedidos, comparison, with_trend=True))
    render_kpi_row(customer_and_service_kpis(pedidos, comparison, with_trend=True))


def render_kpi_row(kpis: list[Kpi]) -> None:
    """One bordered card per KPI; the trend, delta and delta colour are only passed when the KPI has them."""
    for column, kpi in zip(st.columns(len(kpis)), kpis):
        card = {"border": True, "help": kpi.help}
        if kpi.trend:
            card.update(chart_data=list(kpi.trend), chart_type="area")
        if kpi.delta:
            card.update(delta=kpi.delta, delta_color=kpi.delta_color)
        column.metric(kpi.label, kpi.value, **card)


def current_theme() -> str:
    return st.context.theme.type or "light"


def show_figures(table: pd.DataFrame) -> None:
    """The numbers behind a chart, in a collapsed expander."""
    with st.expander("See the figures"):
        st.dataframe(table)


def render_customer_section(pedidos: pd.DataFrame) -> None:
    st.subheader("Customers and purchase patterns")
    segments = customer_segments(pedidos)
    st.plotly_chart(customer_segments_figure(segments, theme=current_theme()))
    show_figures(customer_segments_table(segments))


def render_state_revenue_section(pedidos: pd.DataFrame, all_pedidos: pd.DataFrame, filters: Filters) -> None:
    st.subheader("Revenue by state")
    theme = current_theme()
    states = revenue_by_state(pedidos)
    st.plotly_chart(state_revenue_figure(states, theme=theme))
    show_figures(state_revenue_table(states))
    # The map shows every state of the selected years, so a click can add a state to the selection.
    map_states = revenue_by_state(apply_filters(all_pedidos, Filters(years=filters.years, states=[])))
    st.plotly_chart(
        state_map_figure(map_states, load_brazil_geojson(), selected=filters.states, theme=theme),
        key=MAP_KEY, on_select=partial(toggle_clicked_state, available=tuple(map_states.index)),
        selection_mode="points",
    )
    st.caption("The map always shows every state of the selected years, so a click can add one to the "
               "selection: its title and colours ignore the state filter.")
    st.button("Clear the state selection", on_click=clear_state_selection, disabled=not filters.states)


def toggle_clicked_state(available: tuple[str, ...]) -> None:
    """Callback of the map: runs before the rerun, the only moment the sidebar widget can still be changed."""
    points = st.session_state[MAP_KEY].selection.points
    if points:
        current = st.session_state.get(STATE_FILTER_KEY, [])
        st.session_state[STATE_FILTER_KEY] = toggle_state(current, points[-1]["location"], available)


def clear_state_selection() -> None:
    st.session_state[STATE_FILTER_KEY] = []


def render_monthly_trend_section(pedidos: pd.DataFrame) -> None:
    st.subheader("Orders and revenue over time")
    monthly, hidden = trim_sparse_edges(monthly_trend(pedidos))
    st.plotly_chart(monthly_trend_figure(monthly, theme=current_theme()))
    caption = hidden_months_caption(hidden)
    if caption:
        st.caption(caption)
    show_figures(monthly_trend_table(monthly))


def render_sellers_and_categories_section(catalogo: pd.DataFrame) -> None:
    st.subheader("Top sellers and categories")
    theme = current_theme()
    st.markdown("**Seller KPIs**")
    st.caption("Computed from the sold items (`catalogo_productos.csv`): they follow the year and state filters.")
    render_kpi_row(seller_kpis(catalogo))
    if catalogo.empty:
        st.info("No item sold in the selected years and states.")
        return
    st.caption("Charts: revenue is the sum of item prices, and follows the year and state filters.")
    sellers, categories = top_sellers(catalogo), top_categories(catalogo)
    sellers_column, categories_column = st.columns(2)
    with sellers_column:
        st.plotly_chart(top_sellers_figure(sellers, theme=theme))
        show_figures(ranking_table(sellers, "Seller"))
    with categories_column:
        st.plotly_chart(top_categories_figure(categories, theme=theme))
        show_figures(ranking_table(categories, "Category"))


def render_summary_table_section(pedidos: pd.DataFrame) -> None:
    st.subheader("Summary by state")
    st.caption("Click a column header to sort. Both downloads follow the year and state filters.")
    summary = state_summary(pedidos)
    st.dataframe(summary, hide_index=True, height="content", column_config={
        "Orders": st.column_config.NumberColumn(format="localized"),
        "Revenue (R$)": st.column_config.NumberColumn(format="localized"),
        "Average ticket (R$)": st.column_config.NumberColumn(format="%.2f"),
        "Late deliveries (%)": st.column_config.ProgressColumn(
            format="%.1f", min_value=0, max_value=max([1.0, *summary["Late deliveries (%)"].dropna()])),
        "Avg delivery (days)": st.column_config.NumberColumn(format="%.1f"),
        "Avg review (/5)": st.column_config.NumberColumn(format="%.2f"),
    })
    summary_column, orders_column = st.columns(2)
    summary_column.download_button("Download this table (CSV)", to_csv_bytes(summary),
                                   file_name="summary_by_state.csv", mime="text/csv")
    orders_column.download_button("Download the filtered orders (CSV)", to_csv_bytes(pedidos),
                                  file_name="filtered_orders.csv", mime="text/csv")


def render_delivery_tab(pedidos: pd.DataFrame) -> None:
    st.subheader("Do late deliveries hurt the reviews?")
    theme = current_theme()
    delivered = delivered_orders(pedidos)
    st.caption(f"{len(delivered):,} delivered orders in the selection; orders not delivered have no delivery time.")
    scored, without_review = scored_orders(delivered)
    if can_compare(scored):
        by_lateness, by_band = score_by_lateness(scored), score_by_band(scored)
        st.plotly_chart(review_figure(by_lateness, by_band, theme=theme))
        for caption in (small_group_caption(by_lateness), missing_review_caption(without_review)):
            if caption:
                st.caption(caption)
        show_figures(review_table(by_lateness, by_band))
    else:
        st.info("Too few delivered orders with a review, or none on time or none late, to compare the scores. "
                "Widen the filters.")
    ranking, left_out = late_rate_ranking(delivered)
    if ranking.empty:
        st.info(f"No state has {MIN_STATE_ORDERS} delivered orders in this selection, so no late rate is shown.")
        return
    st.plotly_chart(late_rate_figure(ranking, overall_late_rate(delivered), theme=theme))
    caption = left_out_caption(left_out)
    if caption:
        st.caption(caption)
    st.plotly_chart(late_orders_figure(ranking, delivered, theme=theme))
    show_figures(late_ranking_table(ranking))


def render_film_tab(film_path: Path) -> None:
    """The narrated film of the findings. It is a recording: neither the filters nor new data change it."""
    st.subheader("Where the parcels go")
    if not film_path.exists():
        st.info(f"The film is not available: `{film_path.name}` is missing from `dashboard/assets/`.")
        return
    st.caption("A recording of all orders from 2016 to 2018: it does not follow the filters or new data.")
    st.video(str(film_path))


if __name__ == "__main__":
    main()
