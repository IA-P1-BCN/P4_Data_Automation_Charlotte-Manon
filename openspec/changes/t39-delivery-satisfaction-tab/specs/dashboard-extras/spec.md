## ADDED Requirements

### Requirement: The page is split in two tabs
The page SHALL have two tabs, "Overview" (the current charts) and "Delivery and satisfaction". The filters and the key figures SHALL apply to both.

### Requirement: The new tab shows the conflict in three views
The "Delivery and satisfaction" tab SHALL show: (1) the average review score of delivered orders on time vs late, and by delivery-time band; (2) the late rate by state, worst first, leaving out states with fewer than 100 delivered orders; (3) the number of late orders in those worst states. Each chart title SHALL state the insight for the current selection, computed from the data, and each chart SHALL have the "See the figures" expander.

#### Scenario: Orders without a review
- **WHEN** some delivered orders have no review score
- **THEN** they are left out of the score averages and the number left out is stated

#### Scenario: Selection too small
- **WHEN** the filtered selection has too few delivered orders to compare
- **THEN** the tab says so instead of showing a chart

#### Scenario: States under the threshold
- **WHEN** a state has fewer than 100 delivered orders in the selection
- **THEN** it is left out of the late-rate chart and the page says how many states were left out
