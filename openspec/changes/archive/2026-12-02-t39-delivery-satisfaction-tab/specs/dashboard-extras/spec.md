## ADDED Requirements

### Requirement: The page is split in two tabs
The page SHALL have two tabs, "Overview" (the current charts) and "Delivery and satisfaction". The filters and the key figures SHALL apply to both.

#### Scenario: Filters apply to both tabs
- **WHEN** the user selects the year 2017 in the sidebar
- **THEN** the key figures and the charts of both tabs show 2017 only

### Requirement: The new tab shows the conflict in three views
The "Delivery and satisfaction" tab SHALL show: (1) the average review score of delivered orders on time vs late, and by delivery-time band; (2) the late rate by state, worst first, leaving out states with fewer than 100 delivered orders; (3) the number of late orders in those worst states. Each chart title SHALL state the insight for the current selection, computed from the data, and each chart SHALL have the "See the figures" expander.

#### Scenario: Gap stated from the data
- **WHEN** the late orders score 1.9 points below the on-time ones in the selection
- **THEN** the title of the first chart says so with both averages

#### Scenario: Orders without a review
- **WHEN** some delivered orders have no review score
- **THEN** they are left out of the score averages and the number left out is stated

#### Scenario: Selection too small
- **WHEN** the filtered selection has too few delivered orders to compare
- **THEN** the tab says so instead of showing a chart (fewer than 30 delivered orders with a review, or no order on time, or none late)

#### Scenario: States under the threshold
- **WHEN** a state has fewer than 100 delivered orders in the selection
- **THEN** it is left out of the late-rate chart and the page says how many states were left out
