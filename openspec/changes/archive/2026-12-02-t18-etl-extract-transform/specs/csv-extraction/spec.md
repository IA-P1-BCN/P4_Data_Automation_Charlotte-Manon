## ADDED Requirements

### Requirement: extract runs a query file and returns a DataFrame
`src/olist_ETL.py` SHALL expose `extract(name, engine)`, which reads `queries/<name>.sql` and returns the result of that query as a pandas DataFrame. The SQLAlchemy `engine` is a parameter, so the module holds no credential.

#### Scenario: Query file to DataFrame
- **WHEN** `extract("pedidos", engine)` is called on the loaded Olist database
- **THEN** it returns a DataFrame with the columns of `queries/pedidos.sql`

#### Scenario: Unknown query name
- **WHEN** `queries/<name>.sql` does not exist
- **THEN** a file-not-found error naming the path is raised

### Requirement: transform applies the light cleaning of the pedidos dataset
`transform(name, df)` SHALL return a new DataFrame and leave its input unchanged. For `pedidos`, it SHALL convert `purchase_date` to a date-time and `delivery_days` and `is_late` to the nullable integer type `Int64`, so NULL stays NULL and integers are not shown as floats. The `vendedores` and `catalogo_productos` DataFrames are returned unchanged.

#### Scenario: pedidos types
- **WHEN** `transform("pedidos", df)` receives `delivery_days = [8.0, NULL]`
- **THEN** `delivery_days` and `is_late` have the `Int64` type and the NULL is kept

#### Scenario: Input is not modified
- **WHEN** `transform("pedidos", df)` has run
- **THEN** `purchase_date` in the original `df` is still text

### Requirement: build_datasets returns one clean DataFrame per dataset
`build_datasets(engine)` SHALL run `extract` then `transform` for `pedidos`, `vendedores` and `catalogo_productos`, and return them in a dict keyed by those names.

#### Scenario: The 3 queries
- **WHEN** `build_datasets(engine)` is called on the loaded Olist database
- **THEN** the dict has exactly the 3 keys above and each DataFrame has rows
