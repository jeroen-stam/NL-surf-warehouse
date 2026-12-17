# nl-surf-warehouse

An analytics engineering project that scores hourly surf conditions at
**Scheveningen Noord** and **Katwijk aan Zee** from public Rijkswaterstaat
wave data and KNMI wind observations, using Python ingestion, DuckDB, and dbt.

> **Status:** live sources are wired up and backfilled from November 2026.
> The surfability score (0-5) matches the owner's nl-surf-forecast app and is
> being validated against real sessions; it is not a forecast or safety advice.

## Architecture

```mermaid
flowchart LR
    RWS[RWS Waterinfo<br/>platform Alpha, 10-min] --> ING[Python ingestion]
    KNMI[KNMI uurgegevens<br/>Hoek van Holland + IJmuiden] --> ING
    FIX[Real-source fixtures] --> ING
    ING --> RAW[(DuckDB raw)]
    RAW --> STG[staging: units, UTC, quality flags]
    SEEDS[seeds: spots, sectors,<br/>wind stations, rules] --> INT
    STG --> INT[intermediate: hourly waves +<br/>IDW-interpolated spot wind]
    INT --> MART[marts: dim_spot,<br/>fct_surf_conditions, monthly]
```

## Quick start

Requires Python 3.11+ and `make`. No API keys are needed.

```bash
git clone https://github.com/jeroen-stam/NL-surf-warehouse.git
cd NL-surf-warehouse
make setup
make all                                     # lint, tests, fixture load, dbt build
make ingest START=2026-11-01 END=2026-12-16  # live backfill
make dbt-build
```

After changing a seed (spots, wind sectors, scoring rules), run
`make dbt-rebuild`: the incremental fact table otherwise only reprocesses
the last 3 days, so older hours would keep the old classification.

The database is `warehouse.duckdb` in the repository root; set
`WAREHOUSE_PATH` to use another file.

## Modelling highlights

* **Station selection backed by data.** The RWS catalogue lists many wave
  stations near these spots, but only Hollandse Kust Zuid platform Alpha
  still reports; it lies ~14 km from both. Inland KNMI Voorschoten is closer
  than any coastal station but read 38% lower wind speeds, so it is excluded.
* **Interpolated spot wind.** Neither spot has a weather station. Wind is an
  inverse-distance weighted blend of Hoek van Holland and IJmuiden, with a
  circular mean for direction (ADR 0005).
* **Wind sectors from map data.** Shore normals and the shelter of the
  Scheveningen harbour moles are computed from OpenStreetMap
  (`scripts/derive_spot_geometry.py`, ADR 0007): SW wind is offshore at
  Scheveningen Noord, but not at Katwijk.
* **Source semantics made explicit.** KNMI hour 1-24 interval-end
  timestamps in UT, 0.1-unit integers, calm/variable direction codes; RWS
  frequency bands that would otherwise duplicate rows, cm units, and the
  999999999 missing-value sentinel (ADR 0004, `docs/ASSUMPTIONS.md`).
* **Validated against real sessions.** Owner observations are logged in
  `docs/VALIDATION.md`; observed sessions are locked in as dbt unit tests
  (e.g. SW wind on 12 Dec 2026 was offshore and surfable at Scheveningen).
* **One scoring model across projects.** The 0-5 score from the
  nl-surf-forecast app is ported to dbt with its thresholds and wind x
  period quality matrix in seeds (ADR 0006), so the warehouse can back-test
  the app on measured data.
* **Daylight in SQL.** Solar elevation per spot-hour from the NOAA
  equations in a dbt macro; only hours after first light count as surfable.
* **Late-arriving data.** KNMI lags ~1-2 days; the incremental fact model
  reprocesses a 3-day window so hours first loaded with a gap get completed.

## Data sources

* [Rijkswaterstaat Waterinfo](https://waterinfo.rws.nl/) via the
  [`rws-waterinfo`](https://pypi.org/project/rws-waterinfo/) package:
  Hm0, T1/3, and water temperature at `hollandsekust.zuid.alpha`.
  See [Rijkswaterstaat open data](https://www.rijkswaterstaat.nl/zakelijk/open-data).
* [KNMI hourly station data](https://www.knmi.nl/nederland-nu/klimatologie/uurgegevens)
  (uurgegevens): DD, FH, FX, and T at stations 330 and 225.
  Source: Royal Netherlands Meteorological Institute (KNMI).

## Project structure

* `ingestion/` — source adapters, DuckDB writer, and `config/stations.yml`.
* `scripts/` — one-off analysis, e.g. deriving spot geometry from OSM.
* `tests/` — pytest suite and real-source fixtures from 2026-12-14.
* `dbt_project/` — staging, intermediate, and mart models, seeds, macros,
  and data tests.
* `docs/` — [assumptions](docs/ASSUMPTIONS.md), [ADRs](docs/adr/),
  [validation log](docs/VALIDATION.md), and the
  [owner checklist](docs/TODO_FOR_OWNER.md).

## Roadmap

1. Keep validating the score against logged surf sessions.
2. Add tide (RWS water level) and port the app's tide preference.
3. Dashboard with screenshots in this README.
4. Publish dbt docs and enable a scheduled refresh in CI.
