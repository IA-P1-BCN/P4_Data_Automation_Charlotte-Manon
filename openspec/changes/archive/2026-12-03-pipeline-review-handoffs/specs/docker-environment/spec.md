## ADDED Requirements

### Requirement: Local ports, Docker database settings and one image
`docker-compose.yml` SHALL publish the MySQL and dashboard ports on `127.0.0.1` only, SHALL set `DB_HOST=db` and `DB_PORT=3306` in the `environment` of the `etl` service (so it wins over `.env`, which keeps the host values), and SHALL give the `etl` and `dashboard` services the same `image:` name so one image is built.

#### Scenario: ETL inside Docker with host values in .env
- **WHEN** `.env` has `DB_HOST=localhost` and `DB_PORT=3307`
- **THEN** `docker compose run --rm etl` still reaches the `db` service

#### Scenario: Ports not exposed to the network
- **WHEN** `docker compose ps` lists the published ports
- **THEN** 3307 and 8501 are bound to `127.0.0.1`
