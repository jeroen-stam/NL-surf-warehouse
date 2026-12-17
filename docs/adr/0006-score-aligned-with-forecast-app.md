# ADR 0006: Surfability score aligned with the nl-surf-forecast app

## Context

The starter score (`starter_v1`) was a 0-100 weighted heuristic that gave
zero for any wind class outside an allow-list, so onshore hours could never
be surfable. The owner's experience is that onshore is surfable, just less
nice, and that side-shore wind is still nice when light. The owner's
forecast app (nl-surf-forecast, `src/scoring/surfability.py`) already
encodes this view.

## Decision

Port the forecast app's scoring to dbt, with all values in seeds:

* Wind category: offshore (wind speed irrelevant), onshore_light, or
  onshore_hard (light below 20 km/h = 5.56 m/s). Calm counts as offshore.
* Period tier on T1/3: short (< 6 s), mid, long (>= 7 s).
* Height tier on Hm0: flat (< 0.5 m, score 0), soft, good (>= 0.7 m),
  big (>= 1.5 m), with height scores 1/4/5.
* Score = round-half-up(0.6 x quality[wind, period] + 0.4 x height),
  clipped to 1-5; `is_surfable` = score >= 3 in daylight without data gaps.

Extension beyond the app: `side_light` and `side_hard` for side-onshore and
along-shore wind. side_light scores between offshore and onshore_light;
side_hard equals onshore_hard.

Not ported: tide preference, current warnings, and the long-period penalty
for Katwijk/Noordwijk, which need tide data the warehouse does not load yet.
The app's `sheltered` flag is replaced by the per-spot offshore sectors.

## Consequences

Both projects rate the same conditions the same way, so the warehouse can
back-test the app. Inputs differ: the app uses Open-Meteo swell period
and total wave height near the spot; the warehouse uses measured T1/3 and
Hm0 at platform Alpha ~14 km offshore, which likely reads higher than the
nearshore break, so height tiers may be generous.
