## ADDED Requirements

### Requirement: catalogo_productos.sql returns one row per sold item
`queries/catalogo_productos.sql` SHALL return exactly one row per sold item (grain: `order_id` + `order_item_id`), starting from `order_items`, with no filter on `order_status` and no aggregation. Orders and customers SHALL be reached through inner joins (every item has an order and every order has a customer), so no item is lost or repeated. Products and the category translation SHALL be left joins, so an item whose product has no category or no translation is kept.

#### Scenario: One row per item
- **WHEN** `catalogo_productos.sql` runs on the loaded Olist tables
- **THEN** it returns 112650 rows and (`order_id`, `order_item_id`) is unique

### Requirement: catalogo_productos.sql columns follow the CSV contract
The result SHALL have, in this order, the columns of README section 5.3: `order_id`, `order_item_id`, `category_en`, `seller_id`, `price`, `freight_value`, `purchase_year`, `customer_state`. `purchase_year` SHALL be the year of `order_purchase_timestamp` and `customer_state` SHALL come from `customers`.

#### Scenario: Column names and order
- **WHEN** `catalogo_productos.sql` runs
- **THEN** the columns are exactly the 8 above, in that order

### Requirement: category_en is never NULL
`category_en` SHALL be the English name from `categoria_traduccion`, else the Portuguese `product_category_name`, else `'unknown'` (products with no category, categories with no translation).

#### Scenario: Item without English category
- **WHEN** an item's product has no category, or its category has no translation
- **THEN** its `category_en` is the Portuguese name, or `'unknown'` if the product has no category, and never NULL
