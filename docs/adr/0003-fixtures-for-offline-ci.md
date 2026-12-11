# ADR 0003: Fixtures for offline CI

## Context

Source APIs require credentials and can change or be unavailable, while tests
and CI need deterministic inputs.

## Decision

Commit small, synthetic raw-format fixtures and test parsing and loading
without network calls. Live adapters are opt-in.

## Consequences

CI is reproducible and credential-free. Fixture compatibility does not prove
that a yet-unverified production dataset has the same exact format.
