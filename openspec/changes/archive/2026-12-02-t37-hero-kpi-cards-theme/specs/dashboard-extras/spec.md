## ADDED Requirements

### Requirement: Each KPI is a card with a trend
Every key figure SHALL be shown in a bordered card that keeps its definition tooltip and adds a small monthly trend of that figure over the filtered orders, without the thin first and last months of the data. The trend SHALL be hidden when fewer than 3 months remain, and for "Repeat customers", a share that means nothing inside a single month.

#### Scenario: No year selected
- **WHEN** no purchase year is selected
- **THEN** each card shows its value and its monthly trend, and no delta

### Requirement: The delta compares like with like
When exactly one purchase year is selected, each card SHALL show the change against the previous year, on the same state filter and only on the months present in both years, because the first and last years of the data are partial. A share (late deliveries, repeat customers) changes in points, any other figure in relative %.

#### Scenario: Only usable months count
- **WHEN** a month has under 5 % of the orders of its year's busiest month
- **THEN** it is left out of the comparison, and with fewer than 3 shared months, or no previous year in the data, no delta is shown

#### Scenario: One year selected
- **WHEN** only 2018 is selected
- **THEN** each card shows its change against 2017 on the shared months only, and the tooltip names those months

#### Scenario: Several years or no previous year
- **WHEN** two years are selected, or only 2016
- **THEN** no delta is shown

#### Scenario: Previous year too thin to compare
- **WHEN** only 2017 is selected and 2016 has fewer than 3 usable months
- **THEN** no delta is shown, rather than a change of several hundred percent on a few weeks of orders

### Requirement: The delta colour follows what is good
A rise in late deliveries or in delivery time SHALL be shown as bad and a rise in revenue, orders, average ticket, review score or customers as good. The delta SHALL also carry a sign, so colour is never the only signal.

#### Scenario: Late deliveries go up
- **WHEN** the late deliveries rate rises against the previous year
- **THEN** the delta is shown with a plus sign and in the "bad" colour

### Requirement: A headline sentence leads the page
The top of the page SHALL show one sentence built from the filtered data (revenue change and late share), never typed by hand, and hidden when the data is not enough to compute it.

#### Scenario: Selection too small
- **WHEN** the filtered orders are too few to compute the sentence
- **THEN** no sentence is shown

### Requirement: The app has its own look in light and dark
The app SHALL use a custom theme (colours, font, corner radius) with a light and a dark variant. Chart colours SHALL come from the same palette and pass the palette validator in both modes.

#### Scenario: Switching between light and dark
- **WHEN** the reader switches the Streamlit theme between light and dark
- **THEN** the cards, the headings and the charts all use the colours of that mode

### Requirement: The basis of the changes is visible
When a change is shown, a note under the "Key figures" title SHALL name the two years and the months it covers, and say that the values on the cards cover the whole selection. The same facts stay in the card tooltip.

#### Scenario: One year selected
- **WHEN** only 2018 is selected and 2017 has the same months
- **THEN** the note reads that 2018 is compared with 2017 on those months only

#### Scenario: No change shown
- **WHEN** no change is shown
- **THEN** there is no note
