## ADDED Requirements

### Requirement: Each KPI is a card with a trend
Every key figure SHALL be shown in a bordered card that keeps its definition tooltip and adds a small monthly trend of that figure over the filtered orders. The trend SHALL be hidden when the selection has fewer than 3 months.

#### Scenario: No year selected
- **WHEN** no purchase year is selected
- **THEN** each card shows its value and its monthly trend, and no delta

### Requirement: The delta compares like with like
When exactly one purchase year is selected, each card SHALL show the change against the previous year, on the same filters and only on the months present in both years, because the first and last years of the data are partial. When the two years share no month, or the previous year is not in the data, no delta SHALL be shown.

#### Scenario: One year selected
- **WHEN** only 2017 is selected
- **THEN** each card shows its change against 2016 on the shared months only, and the tooltip names those months

#### Scenario: Several years or no previous year
- **WHEN** two years are selected, or only 2016
- **THEN** no delta is shown

### Requirement: The delta colour follows what is good
A rise in late deliveries or in delivery time SHALL be shown as bad and a rise in revenue, orders, average ticket, review score or customers as good. The delta SHALL also carry a sign, so colour is never the only signal.

### Requirement: A headline sentence leads the page
The top of the page SHALL show one sentence built from the filtered data (revenue change and late share), never typed by hand, and hidden when the data is not enough to compute it.

#### Scenario: Selection too small
- **WHEN** the filtered orders are too few to compute the sentence
- **THEN** no sentence is shown

### Requirement: The app has its own look in light and dark
The app SHALL use a custom theme (colours, font, corner radius) with a light and a dark variant. Chart colours SHALL come from the same palette and pass the palette validator in both modes.
