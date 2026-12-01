## ADDED Requirements

### Requirement: T17 SQL: queries/catalogo_productos.sql (grain: one sold item)
The project SHALL deliver T17 (issue #17): SQL: queries/catalogo_productos.sql (grain: one sold item).

#### Scenario: T17 acceptance criteria are met
- WHEN T17 is reviewed against its acceptance criteria
- THEN (`order_id`, `order_item_id`) is unique; 112650 rows
- AND `category_en` is never NULL (English, else Portuguese, else `'unknown'`)
- AND Columns match the contract
