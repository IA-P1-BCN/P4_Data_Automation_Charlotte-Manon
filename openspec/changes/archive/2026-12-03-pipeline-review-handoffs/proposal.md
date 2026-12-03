## Why

Four review agents audited the repo and the findings were sent as `handoff` issues (#136, #140, #141, #142, #143, #144). The ETL accepted wrong data silently in several cases (a lost item, an empty dataset, a renamed column), compared money with float tolerance, filled delivery fields for canceled orders, and exposed local ports on the network.

## What Changes

- `validate_grain` also rejects empty datasets and columns that differ from the CSV contract, reconciles `catalogo_productos` and `vendedores` with `order_items`, and compares every sum in whole cents (#140, #141).
- `pedidos.sql` fills `delivery_days` and `is_late` only for delivered orders (#136).
- `scripts/load_olist.py` checks the row count of each table and reports errors in one line; `.env` is read by the entry points, not at import (#144).
- Compose binds MySQL and the dashboard to 127.0.0.1, gives the `etl` service its Docker `DB_HOST`/`DB_PORT` and one shared image (#143).
- CI lists skipped tests (`-rs`) and the PR template asks for a local run with MySQL (#142, partial: CI has no MySQL).

## Capabilities

### Modified Capabilities
- `grain-validation`: new checks, cents comparison
- `csv-extraction`: delivery fields rule, .env read by entry points
- `docker-environment`: local-only ports, etl environment, shared image

## Impact

- Issues: #136, #140, #141, #142, #143, #144 (IA-P1-BCN/P4_Data_Automation_Charlotte-Manon)
- Assignee: @Charlottedoulcet
