## Decisions

- **`st.fragment(run_every="5s")`**: native Streamlit, no new dependency. It reruns only a tiny function, not the whole page, every 5 seconds.
- **Signature** = the modification times of `pedidos`, `vendedores` and `catalogo_productos` in `output/` (the paths the dashboard already uses). The first signature seen is kept in `st.session_state`; a different one triggers `st.rerun()`, which reruns the whole page so `load_csv` sees the new modification time.
- **No filter loss**: the widgets keep their values in the session across a rerun.
- **Data date**: the latest of the 3 modification times, shown as "Data as of <time>" under the title. If a file is missing the dashboard already shows its own error; the refresh must not add a second one.
- **Relation to the "Update button" (#158)**: the automatic refresh complements a manual button, it does not replace it, and this change decides nothing about the button. A button that imports new data into the pipeline is a different action from this refresh, which only re-reads the CSV files already produced.
