## ADDED Requirements

### Requirement: T16 SQL: queries/vendedores.sql (grain: one seller)
The project SHALL deliver T16 (issue #16): SQL: queries/vendedores.sql (grain: one seller).

#### Scenario: T16 acceptance criteria are met
- WHEN T16 is reviewed against its acceptance criteria
- THEN `seller_id` is unique (3095 sellers max)
- AND Columns match the contract
- AND Revenue definition documented
- AND `avg_review_score` counts each (seller, order) pair once
- AND Note: no year or customer state here, so dashboard filters do not apply to this CSV
