# ADR 0001: DuckDB for development

## Context

The project needs a reproducible local warehouse without requiring a managed
database service or credentials.

## Decision

Use DuckDB through dbt-duckdb for development and fixture-based CI. Keep model
SQL portable and show a commented Snowflake alternative in the example
profile.

## Consequences

Developers can build locally from one file. Production adapter-specific
settings and any warehouse differences must be validated before deployment.
