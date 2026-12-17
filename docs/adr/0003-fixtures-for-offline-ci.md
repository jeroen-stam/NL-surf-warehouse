# ADR 0003: Fixtures for offline CI

## Context

Source APIs can change or be unavailable, while tests and CI need
deterministic inputs.

## Decision

Commit small excerpts of real source responses and test parsing and loading
without network calls. Live adapters are opt-in (`make ingest`) and their
HTTP clients are injectable for tests.

* `tests/fixtures/knmi_uurgegevens.txt`: the unmodified uurgegevens response
  for stations 330 and 225 on 2026-12-14.
* `tests/fixtures/rws_alpha_observations.csv`: the rws-waterinfo output
  columns used by the adapter for Hm0, T1/3, and T at Hollandse Kust Zuid
  platform Alpha on 2026-12-14 (Europe/Amsterdam day).

## Consequences

CI is reproducible and credential-free, and the fixtures exercise the real
source formats (0.1 units, HH=24, blank temperature at IJmuiden, cm wave
heights, NaN hoedanigheid). Edge cases absent from the excerpt (calm,
variable direction, missing-value sentinels) are covered by inline unit test
data. Fixtures do not detect future upstream format changes; the adapters
fail loudly on unexpected columns, series, units, or stations instead.
