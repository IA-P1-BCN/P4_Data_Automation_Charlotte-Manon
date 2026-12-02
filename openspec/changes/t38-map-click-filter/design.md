## Context

The map (T33) is a Plotly choropleth. The sidebar state filter is a multiselect and is the single source of truth.

## Decisions

**A click sets the sidebar selection.** One selection, two ways to change it, so the two cannot contradict each other.

**The toggle logic is a pure function** (current selection + clicked state -> new selection), tested without Streamlit.

## Risks

- **To verify first, before coding:** that a click on a choropleth state can be read back from the Streamlit chart (selection events), and how. Check the Streamlit docs (Context7) and test on the real figure. Fallback if it does not select: a scatter-geo layer on the state centres, or a state selector next to the map.
