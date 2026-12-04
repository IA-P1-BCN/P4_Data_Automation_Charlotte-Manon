## ADDED Requirements

### Requirement: The 4 required KPIs
The "Key figures" section SHALL show 4 `st.metric` computed from the filtered `pedidos`, as defined in README section 6:

| KPI | Calculation | Display |
|---|---|---|
| Total revenue | sum of `payment_total` | `R$ 1,234,567` |
| Orders | number of rows | `12,345` |
| Average ticket | total revenue / orders | `R$ 154.20` |
| Late deliveries | mean of `is_late` over delivered orders (rows where `is_late` is not empty) | `8.1 %` |

Each metric has a help tooltip giving its calculation.

#### Scenario: Values on the full data
- **WHEN** no filter is selected
- **THEN** the 4 values equal the calculations above on the whole `pedidos.csv`

#### Scenario: Values follow the filters
- **WHEN** the user selects years or states
- **THEN** the 4 values are recomputed on the filtered orders only

#### Scenario: No delivered order in the selection
- **WHEN** the filtered orders contain no delivered order
- **THEN** "Late deliveries" shows `—` instead of an error or `nan`

### Requirement: Optional customer and service KPIs
A second row SHALL show 4 optional KPIs from README section 6, computed from the same filtered `pedidos`: average delivery time (mean of `delivery_days`, in days), average review score (mean of `review_score`, out of 5), unique customers (distinct `customer_unique_id`), and repeat customers (customers with 2 or more orders / unique customers, in %). Empty values (NULL per README section 5.5) are left out of the means.

#### Scenario: Optional KPIs follow the filters
- **WHEN** filters are applied
- **THEN** the 4 optional values are recomputed on the filtered orders, and a mean with no value shows `—`
