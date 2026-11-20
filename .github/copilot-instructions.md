# Copilot project conventions

* Use Python 3.11+, type hints on all functions, docstrings on public
  functions, structured logging, and no `print`.
* Keep ingestion deterministic and testable offline. Use the committed
  fixtures; never require credentials or network access for tests or CI.
* Do not invent source station/location/quantity/dataset identifiers. Use
  `TODO_VERIFY` in configuration and list owner actions in
  `docs/TODO_FOR_OWNER.md`.
* Keep credentials in environment variables only; never commit secrets.
* Keep dbt models warehouse-agnostic. Use DuckDB for local development and
  preserve portability to Snowflake.
* Drive surfability thresholds and weights from `surfability_rules.csv`.
* Add focused tests for behavior changes and run lint, pytest, and dbt build.
* Follow existing formatting and naming conventions; explain assumptions in
  `docs/ASSUMPTIONS.md`.
