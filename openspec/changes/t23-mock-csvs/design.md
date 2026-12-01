## Context

The dashboard (T24–T33) must be built before the ETL produces real CSVs (T21). Python cannot run on Manon's machine (Windows Smart App Control), so everything runs in the project's Docker image. `output/*.csv` is git-ignored, and the mock files stay local: they are only a stand-in until the real files exist.

## Goals / Non-Goals

**Goals:** reproducible mock files that follow the contract (README §5), including the §5.5 edge cases, varied enough for every KPI, chart and filter.

**Non-Goals:** realistic Olist statistics; the "mock data" banner in the dashboard (T24 reads the `mock-` prefix).

## Decisions

- **Committed generator, git-ignored output.** `dashboard/mock_data.py` is committed; the CSVs it writes are not. Anyone can regenerate the mocks; the real ETL simply overwrites them.
- **Mock marking through ids, not a column.** Adding a column would break the contract. Every `order_id`, `customer_unique_id` and `seller_id` starts with `mock-`; the dashboard detects it.
- **Orders first, then items, then sellers.** `pedidos` and `catalogo_productos` are generated together (items belong to orders); `vendedores` is aggregated from the items, so the three files agree by construction, and `avg_review_score` follows the §5.5 rule (one score per distinct seller–order pair).
- **Self-check before writing.** The script asserts the contract columns and the grain keys, and writes nothing if a check fails, the same safeguard as the ETL.
- **Fixed seed** (`numpy.random.default_rng(42)`) so two runs give identical files.
- **Run in Docker:** the `etl` service already mounts `output/` read-write; the script is mounted on top so no rebuild is needed:
  `docker compose run --rm --no-deps -v ./dashboard:/app/dashboard etl python dashboard/mock_data.py`

## Risks / Trade-offs

- The mock files and the real ones have the same names: once Charlotte's ETL runs, the mocks are gone (intended). Regenerate them with the command above if needed.
- Mock distributions are invented; KPI values on mocks mean nothing. The banner in T24 makes this visible.
