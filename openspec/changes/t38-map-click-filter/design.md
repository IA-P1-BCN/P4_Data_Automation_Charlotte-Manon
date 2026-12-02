## Context

The map (T33) is a Plotly choropleth. The sidebar state filter is a multiselect (`key="state_filter"`) and is the single source of truth. The map is drawn in the page body, after the sidebar widget has been created.

## Decisions

**A click sets the sidebar selection.** One selection, two ways to change it, so the two cannot contradict each other.

**The click is read with `st.plotly_chart(..., on_select=<callback>, selection_mode="points", key="state_map")`.** Checked in the Streamlit docs: `event.selection.points` carries the clicked point, and a point of the revenue trace has its state code as `location`. A callback is required, not `on_select="rerun"`: Streamlit forbids changing a widget's `session_state` value after the widget exists in the same run, but a callback runs before the rerun, so it can update `st.session_state["state_filter"]`.

**The toggle logic is a pure function** `toggle_state(selection, clicked, available) -> list[str]` (current selection + clicked state -> new selection), tested without Streamlit. A state not in `available` (no orders under the year filter) returns the selection unchanged.

**The map shows the selection.** Unselected states with data are drawn in the context grey while a selection exists (no selection = all coloured). The figure then changes with every click, which also resets the chart's own selection, so a state can be clicked again to un-toggle it.

**Clear is a button** next to the map that empties `state_filter` (callback, same reason as above). An empty selection means all states, as today.

**Seller KPIs:** the existing sidebar caption already says they ignore the filters; add the same one-line note next to the seller KPIs.

## Risks

- **Click on a no-data state:** the grey context trace is not selectable (`hoverinfo="skip"`); if a point still comes back, `toggle_state` ignores it.
- **First apply step, before the rest:** confirm in the running app (Docker, mock data) that a click really arrives in the callback. Fallback if it does not: a scatter-geo layer on the state centres, or a state selector next to the map.
