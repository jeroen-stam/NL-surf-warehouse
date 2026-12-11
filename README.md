# nl-surf-warehouse

An offline-first analytics engineering project for hourly surf conditions on
the Dutch North Sea coast. The pipeline is designed to combine Rijkswaterstaat
Waterinfo wave observations and KNMI meteorological observations, then publish
a surfability score per spot and monthly surfability summaries.

> **Prototype status:** all real station, location, quantity, dataset, and
> version identifiers still require owner verification. Seed spot values are
> illustrative, not operational recommendations. See
> [docs/TODO_FOR_OWNER.md](docs/TODO_FOR_OWNER.md) before using live ingestion
> or interpreting scores as real-world conditions.

## Architecture

```mermaid
flowchart LR
    RWS[Rijkswaterstaat Waterinfo] --> ING[Python ingestion]
    KNMI[KNMI Data Platform] --> ING
    FIX[Committed offline fixtures] --> ING
    ING --> RAW[(DuckDB raw schema)]
    RAW --> STG[dbt staging views]
    STG --> INT[dbt intermediate models]
    INT --> MART[dbt marts]
    MART --> DASH[Dashboard / downstream analytics]
```

## Quick start

Requires Python 3.11 or newer and `make`. The commands below use the committed
fixtures and do not require API keys or source-network access.

```bash
git clone <repository-url>
cd nl-surf-warehouse
make setup
make all
```

The default database is `warehouse.duckdb` in the repository root. Set
`WAREHOUSE_PATH` to use another local path. For live KNMI ingestion, export
`KNMI_API_KEY`; source identifiers must first be verified in
`ingestion/config/stations.yml`.

## Data sources and licences

* [Rijkswaterstaat Waterinfo](https://waterinfo.rws.nl/) provides the
  wave, water-level, and water-temperature observations used through the
  [`rws-waterinfo` package](https://pypi.org/project/rws-waterinfo/). Confirm
  the applicable [Rijkswaterstaat open-data guidance](https://www.rijkswaterstaat.nl/zakelijk/open-data)
  and attribution requirements before redistributing downloaded data.
* [KNMI Data Platform](https://dataplatform.knmi.nl/) provides meteorological
  data through its [Open Data API documentation](https://developer.dataplatform.knmi.nl/open-data-api).
  The [KNMI FAQ](https://developer.dataplatform.knmi.nl/faq) describes the
  platform's data-use policy; consult the selected dataset's displayed licence
  before publishing or redistributing it.

The API wrapper contract and KNMI Open Data file endpoints are documented, but
the project's specific measurements, dataset version, station identifiers,
formats, and licences must be checked against the selected source products.

## Project structure

* `ingestion/` — source adapters, common DuckDB/write utilities, and station
  configuration.
* `tests/fixtures/` — small, committed raw-format examples for fully offline
  tests and local development.
* `dbt_project/` — source declarations, staging/intermediate/mart models,
  seeds, macros, and data-quality tests.
* `docs/` — assumptions and architecture decision records.

## Design decisions

* DuckDB is the zero-service local development warehouse; the dbt models use
  portable SQL patterns and a commented Snowflake profile example.
* Surfer rule thresholds and weights are a seed so the scoring assumptions are
  visible and changeable without burying them in model logic.
* Fixture-driven ingestion provides deterministic tests without source
  credentials or network calls.
* Raw tables are replaced idempotently for a source and requested date range,
  with `_source`, `_loaded_at`, and `_batch_id` lineage columns.

More detail is in [docs/adr/](docs/adr/) and
[docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md).

## Roadmap

1. Verify station/quantity mappings, KNMI dataset selection, and terms.
2. Run a small credentialed backfill and validate units, timestamps, and
   source-specific quality flags.
3. Tune the explicitly illustrative surfability rules with local domain
   expertise.
4. Add a dashboard only after the mappings and score have been validated.

## Dashboard screenshots

_Placeholder: add screenshots after a dashboard has been built and the source
mappings have been verified._
