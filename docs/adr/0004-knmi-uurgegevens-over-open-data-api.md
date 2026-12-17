# ADR 0004: KNMI uurgegevens instead of the Open Data API

## Context

The first KNMI adapter targeted the KNMI Data Platform Open Data API. That
route needs an API key, the relevant hourly in-situ datasets are distributed
as NetCDF rather than CSV, and the adapter would need a file listing,
download, and NetCDF parser before producing a single row.

KNMI also publishes validated hourly station data through the
`daggegevens.knmi.nl/klimatologie/uurgegevens` endpoint: a keyless POST that
returns comma-separated text with a commented header.

## Decision

Ingest wind (DD, FH, FX) and air temperature (T) from the uurgegevens
endpoint for coastal stations 330 (Hoek van Holland) and 225 (IJmuiden).

Source semantics handled in the adapter and staging:

* FH, FX, and T are integers in 0.1 units; scale factors live in
  `stations.yml`.
* `HH` is the **end** of the hourly interval in UT and runs 1-24; hour 24 is
  00:00 UTC on the next day. Raw rows keep the interval end; staging derives
  `hour_start_utc` so wind aligns with RWS hour buckets.
* DD 0 (calm) and 990 (variable) are not directions and become NULL.
* The endpoint applies the hour part of `start`/`end` as a per-day hour
  window, and `end=...24` rolls into the next day. The adapter therefore
  requests whole days (01-24) from the day before the range and lets the raw
  writer trim to the requested UTC interval.

## Consequences

No credentials in CI or for contributors. Data lags real time by roughly
1-2 days, which is acceptable for an analytical (not forecasting) warehouse;
the incremental fact model reprocesses a 3-day window so late wind data fills
earlier gaps. The endpoint is less formally versioned than the Open Data API,
so the parser fails loudly on a missing header or column.
