## ADDED Requirements

### Requirement: T24 dashboard/app.py: structure and cached CSV loading
The project SHALL deliver T24 (issue #24): dashboard/app.py: structure and cached CSV loading.

#### Scenario: T24 acceptance criteria are met
- WHEN T24 is reviewed against its acceptance criteria
- THEN Dashboard opens with `streamlit run dashboard/app.py`
- AND Loaders use `@st.cache_data`
- AND Friendly message if `output/` has no CSV yet
