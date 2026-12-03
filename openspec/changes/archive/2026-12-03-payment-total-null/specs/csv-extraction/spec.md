## RENAMED Requirements
- FROM: `### Requirement: payment_total is the sum of payments and never NULL`
- TO: `### Requirement: payment_total is the sum of payments, NULL without payment`

## MODIFIED Requirements

### Requirement: payment_total is the sum of payments, NULL without payment
`payment_total` SHALL be the sum of `payment_value` of the order, and NULL when the order has no payment row. An order whose payments sum to 0 (vouchers) keeps 0.

#### Scenario: Revenue check
- **WHEN** `payment_total` is summed over all rows
- **THEN** the result equals `SUM(payment_value)` of `order_payments`

#### Scenario: Order without payment
- **WHEN** an order has no row in `order_payments`
- **THEN** its `payment_total` is NULL, not 0
