# ADR 0002: Surfability rules as a seed

## Context

Thresholds and weights are assumptions likely to evolve and should be reviewable
without editing model expressions.

## Decision

Store thresholds, allowed wind classes, component weights, and the surfable
score threshold in `surfability_rules.csv`; the scoring macro reads that row.

## Consequences

Rule edits are visible in code review and rebuilds. The initial values remain
illustrative and must not be presented as validated advice.
